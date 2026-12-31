"""TI WhatsApp API.

TI WhatsApp has no doctypes of its own. A "chat" is every `WhatsApp Message`
(frappe_whatsapp) of one WhatsApp Account with one phone number: the `from`
field for incoming messages, the `to` field for outgoing ones. Sending inserts
an Outgoing `WhatsApp Message`, and frappe_whatsapp's `before_insert` sends it
to Meta.

Every endpoint checks `check_app_permission()` first, then reads and writes
the frappe_whatsapp records with ignore_permissions, because those doctypes
give permissions to System Manager only.
"""

import json
import re

import frappe
from frappe import _
from frappe.utils import add_to_date, cint, get_datetime, get_fullname, now_datetime

from ti_whatsapp.permissions import check_app_permission, get_agent_users

MEDIA_TYPES = ("image", "video", "audio", "document")
SEND_TYPES = ("text", *MEDIA_TYPES)
READ_STATUS = "marked as read"  # set by frappe_whatsapp's send_read_receipt()
UNASSIGNED = "__unassigned__"
SESSION_HOURS = 24  # Meta's customer service window

MESSAGE_COLUMNS = (
	"m.name",
	"m.type",
	"m.status",
	"m.message",
	"m.content_type",
	"m.attach",
	"m.message_id",
	"m.is_reply",
	"m.reply_to_message_id",
	"m.creation",
	"m.message_type",
	"m.template",
	"m.template_parameters",
	"m.owner",
	"m.profile_name",
	"m.whatsapp_account",
	"m.`from`",
	"m.`to`",
)


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def normalize_number(number: str | None) -> str:
	"""Strip '+', spaces and '-' — the same characters `number_sql` strips."""
	return (number or "").replace("+", "").replace(" ", "").replace("-", "")


def number_sql(alias: str = "m") -> str:
	"""SQL expression for the chat number of a `WhatsApp Message` row."""
	column = f"IF({alias}.`type` = 'Incoming', {alias}.`from`, {alias}.`to`)"
	return f"REPLACE(REPLACE(REPLACE(IFNULL({column}, ''), '+', ''), ' ', ''), '-', '')"


def is_whatsapp_chat_installed() -> bool:
	return "whatsapp_chat" in frappe.get_installed_apps()


def validate_account(account: str):
	if not account or not frappe.db.exists("WhatsApp Account", account):
		frappe.throw(_("WhatsApp Account {0} not found").format(account))


def validate_number(number: str) -> str:
	number = normalize_number(number)
	if not re.fullmatch(r"\d{6,15}", number):
		frappe.throw(_("Enter the number with country code, digits only (for example 919876543210)"))
	return number


def message_to_dict(row) -> dict:
	"""The message shape the frontend uses, from a SQL row or a Document."""
	get = row.get
	msg_type = get("type")
	number = get("from") if msg_type == "Incoming" else get("to")
	return {
		"name": get("name"),
		"type": msg_type,
		"status": get("status"),
		"message": get("message"),
		"content_type": get("content_type") or "text",
		"attach": get("attach"),
		"message_id": get("message_id"),
		"is_reply": cint(get("is_reply")),
		"reply_to_message_id": get("reply_to_message_id"),
		"creation": str(get("creation")),
		"message_type": get("message_type"),
		"template": get("template"),
		"owner": get("owner"),
		"profile_name": get("profile_name"),
		"account": get("whatsapp_account"),
		"number": normalize_number(number),
	}


def get_profile_names(numbers: list[str]) -> dict[str, str]:
	"""Normalized number -> WhatsApp Profiles.profile_name."""
	if not numbers:
		return {}
	candidates = list(numbers) + [f"+{n}" for n in numbers]
	rows = frappe.get_all(
		"WhatsApp Profiles",
		filters={"number": ["in", candidates]},
		fields=["number", "profile_name"],
		order_by="modified asc",
		ignore_permissions=True,
	)
	names = {}
	for row in rows:
		if row.profile_name:
			names[normalize_number(row.number)] = row.profile_name
	return names


def get_assignments() -> dict[str, str]:
	"""Normalized number -> assigned user, from whatsapp_chat's WhatsApp Contact."""
	if not is_whatsapp_chat_installed():
		return {}
	assignments = {}
	for row in frappe.get_all(
		"WhatsApp Contact", fields=["mobile_no", "email"], ignore_permissions=True
	):
		number = normalize_number(row.mobile_no)
		if number and (row.email or number not in assignments):
			assignments[number] = row.email or ""
	return assignments


def get_window(account: str, number: str) -> dict:
	"""Meta's 24-hour window opens with the customer's last message.

	Reactions are left out on purpose: whether a reaction opens the window is
	not stated here, so the window is only counted from real messages.
	"""
	last_incoming = frappe.db.sql(
		f"""
		SELECT MAX(m.creation)
		FROM `tabWhatsApp Message` m
		WHERE m.whatsapp_account = %(account)s
			AND m.`type` = 'Incoming'
			AND IFNULL(m.content_type, 'text') != 'reaction'
			AND {number_sql()} = %(number)s
		""",
		{"account": account, "number": number},
	)[0][0]
	if not last_incoming:
		return {"open": False, "expires_at": None}
	expires_at = add_to_date(get_datetime(last_incoming), hours=SESSION_HOURS)
	return {"open": expires_at > now_datetime(), "expires_at": str(expires_at)}


def publish(event: str, data: dict):
	for user in get_agent_users():
		frappe.publish_realtime(event, data, user=user, after_commit=True)


def get_message(name: str) -> dict:
	row = frappe.db.sql(
		f"SELECT {', '.join(MESSAGE_COLUMNS)} FROM `tabWhatsApp Message` m WHERE m.name = %s",
		name,
		as_dict=True,
	)
	return decorate_messages(row)[0] if row else {}


def decorate_messages(rows) -> list[dict]:
	"""Add quoted message, reactions and sender name to each message."""
	messages = [message_to_dict(r) for r in rows]
	if not messages:
		return messages

	account = messages[0]["account"]
	ids = [m["message_id"] for m in messages if m["message_id"]]
	reply_ids = list({m["reply_to_message_id"] for m in messages if m["is_reply"] and m["reply_to_message_id"]})

	quoted = {}
	if reply_ids:
		for row in frappe.db.sql(
			f"""
			SELECT {", ".join(MESSAGE_COLUMNS)}
			FROM `tabWhatsApp Message` m
			WHERE m.whatsapp_account = %(account)s AND m.message_id IN %(ids)s
			""",
			{"account": account, "ids": reply_ids},
			as_dict=True,
		):
			quoted[row.message_id] = message_to_dict(row)

	# WhatsApp keeps one reaction per person per message: the latest one wins,
	# and an empty emoji removes it.
	reactions: dict[str, dict[str, dict]] = {}
	if ids:
		for row in frappe.db.sql(
			"""
			SELECT m.`type`, m.message, m.reply_to_message_id, m.creation
			FROM `tabWhatsApp Message` m
			WHERE m.whatsapp_account = %(account)s
				AND m.content_type = 'reaction'
				AND m.reply_to_message_id IN %(ids)s
			ORDER BY m.creation ASC
			""",
			{"account": account, "ids": ids},
			as_dict=True,
		):
			reactions.setdefault(row.reply_to_message_id, {})[row.type] = {
				"emoji": row.message,
				"from_me": row.type == "Outgoing",
			}

	# Template messages sent outside TI WhatsApp have no `message`: show the
	# template body, filled with the values frappe_whatsapp stored.
	template_names = list({m["template"] for m in messages if m["template"] and not m["message"]})
	bodies = {}
	if template_names:
		bodies = dict(
			frappe.get_all(
				"WhatsApp Templates",
				filters={"name": ["in", template_names]},
				fields=["name", "template"],
				as_list=True,
				ignore_permissions=True,
			)
		)

	fullnames = {}
	for m, row in zip(messages, rows, strict=True):
		if m["template"] and not m["message"] and bodies.get(m["template"]):
			m["message"] = render_template(bodies[m["template"]], row.get("template_parameters"))
		m["quoted"] = quoted.get(m["reply_to_message_id"]) if m["is_reply"] else None
		m["reactions"] = [r for r in reactions.get(m["message_id"], {}).values() if r["emoji"]]
		if m["type"] == "Outgoing" and m["owner"]:
			if m["owner"] not in fullnames:
				fullnames[m["owner"]] = get_fullname(m["owner"])
			m["sender_name"] = fullnames[m["owner"]]
	return messages


# ---------------------------------------------------------------------------
# endpoints
# ---------------------------------------------------------------------------


@frappe.whitelist()
def get_accounts():
	check_app_permission()
	return frappe.get_all(
		"WhatsApp Account",
		filters={"status": "Active"},
		fields=["name", "account_name", "phone_id", "is_default_incoming", "is_default_outgoing"],
		order_by="is_default_incoming desc, account_name asc",
		ignore_permissions=True,
	)


@frappe.whitelist()
def get_chats(account: str, search: str | None = None, agent: str | None = None, start: int = 0, page_length: int = 50):
	"""Chats of one account, newest first, with unread count and last message."""
	check_app_permission()
	validate_account(account)

	values = {
		"account": account,
		"start": max(cint(start), 0),
		"page_length": min(max(cint(page_length), 1), 200),
	}
	conditions = []

	search = (search or "").strip()
	if search:
		search_parts = []
		digits = normalize_number(search)
		if digits.isdigit():
			values["number_search"] = f"%{digits}%"
			search_parts.append("t.chat_number LIKE %(number_search)s")
		profile_numbers = [
			normalize_number(n)
			for n in frappe.get_all(
				"WhatsApp Profiles",
				filters={"profile_name": ["like", f"%{search}%"]},
				pluck="number",
				ignore_permissions=True,
			)
			if n
		]
		if profile_numbers:
			values["profile_numbers"] = profile_numbers
			search_parts.append("t.chat_number IN %(profile_numbers)s")
		if not search_parts:
			return []
		conditions.append(f"({' OR '.join(search_parts)})")

	assignments = get_assignments()
	if agent and is_whatsapp_chat_installed():
		if agent == UNASSIGNED:
			assigned = [n for n, user in assignments.items() if user]
			if assigned:
				values["agent_numbers"] = assigned
				conditions.append("t.chat_number NOT IN %(agent_numbers)s")
		else:
			numbers = [n for n, user in assignments.items() if user == agent]
			if not numbers:
				return []
			values["agent_numbers"] = numbers
			conditions.append("t.chat_number IN %(agent_numbers)s")

	where = "".join(f" AND {c}" for c in conditions)
	chats = frappe.db.sql(
		f"""
		SELECT t.chat_number, MAX(t.creation) AS last_time,
			SUM(CASE WHEN t.`type` = 'Incoming'
				AND IFNULL(t.content_type, 'text') != 'reaction'
				AND IFNULL(t.status, '') != %(read_status)s
				THEN 1 ELSE 0 END) AS unread
		FROM (
			SELECT {number_sql()} AS chat_number, m.creation, m.`type`, m.content_type, m.status
			FROM `tabWhatsApp Message` m
			WHERE m.whatsapp_account = %(account)s
		) t
		WHERE t.chat_number != ''{where}
		GROUP BY t.chat_number
		ORDER BY last_time DESC
		LIMIT %(start)s, %(page_length)s
		""",
		{**values, "read_status": READ_STATUS},
		as_dict=True,
	)
	if not chats:
		return []

	numbers = [c.chat_number for c in chats]
	last_messages = {}
	for row in frappe.db.sql(
		f"""
		SELECT * FROM (
			SELECT {", ".join(MESSAGE_COLUMNS)}, {number_sql()} AS chat_number,
				ROW_NUMBER() OVER (PARTITION BY {number_sql()} ORDER BY m.creation DESC, m.name DESC) AS rn
			FROM `tabWhatsApp Message` m
			WHERE m.whatsapp_account = %(account)s AND {number_sql()} IN %(numbers)s
		) x
		WHERE x.rn = 1
		""",
		{"account": account, "numbers": numbers},
		as_dict=True,
	):
		last_messages[row.chat_number] = message_to_dict(row)

	profiles = get_profile_names(numbers)
	return [
		{
			"number": c.chat_number,
			"title": profiles.get(c.chat_number) or f"+{c.chat_number}",
			"profile_name": profiles.get(c.chat_number),
			"unread": cint(c.unread),
			"last_time": str(c.last_time),
			"last_message": last_messages.get(c.chat_number),
			"assigned_to": assignments.get(c.chat_number) or None,
		}
		for c in chats
	]


@frappe.whitelist()
def get_chat(account: str, number: str):
	"""Header data of one chat: name, 24-hour window and assigned agent."""
	check_app_permission()
	validate_account(account)
	number = validate_number(number)
	profile_name = get_profile_names([number]).get(number)
	return {
		"number": number,
		"title": profile_name or f"+{number}",
		"profile_name": profile_name,
		"window": get_window(account, number),
		"assigned_to": get_assignments().get(number) or None,
	}


@frappe.whitelist()
def get_messages(account: str, number: str, before: str | None = None, limit: int = 40):
	"""Messages of one chat, oldest first. `before` is a creation timestamp for paging up."""
	check_app_permission()
	validate_account(account)
	number = validate_number(number)
	values = {"account": account, "number": number, "limit": min(max(cint(limit), 1), 200)}
	before_condition = ""
	if before:
		values["before"] = get_datetime(before)
		before_condition = "AND m.creation < %(before)s"

	rows = frappe.db.sql(
		f"""
		SELECT {", ".join(MESSAGE_COLUMNS)}
		FROM `tabWhatsApp Message` m
		WHERE m.whatsapp_account = %(account)s
			AND {number_sql()} = %(number)s
			AND IFNULL(m.content_type, 'text') != 'reaction'
			{before_condition}
		ORDER BY m.creation DESC, m.name DESC
		LIMIT %(limit)s
		""",
		values,
		as_dict=True,
	)
	rows.reverse()
	return {"messages": decorate_messages(rows), "has_more": len(rows) == values["limit"]}


@frappe.whitelist(methods=["POST"])
def send_message(
	account: str,
	number: str,
	message: str | None = None,
	content_type: str = "text",
	attach: str | None = None,
	reply_to: str | None = None,
):
	"""Send text or media inside the 24-hour window."""
	check_app_permission()
	validate_account(account)
	number = validate_number(number)

	if content_type not in SEND_TYPES:
		frappe.throw(_("Content type {0} is not supported").format(content_type))
	if content_type == "text" and not (message or "").strip():
		frappe.throw(_("Message is empty"))
	if content_type in MEDIA_TYPES and not attach:
		frappe.throw(_("Attach a file to send"))
	if not get_window(account, number)["open"]:
		frappe.throw(
			_("The 24-hour window is closed. Send an approved template to start the conversation again.")
		)

	doc = frappe.get_doc(
		{
			"doctype": "WhatsApp Message",
			"type": "Outgoing",
			"to": number,
			"whatsapp_account": account,
			"content_type": content_type,
			# Meta takes no caption on audio
			"message": None if content_type == "audio" else message,
			"attach": attach if content_type in MEDIA_TYPES else None,
			"is_reply": 1 if reply_to else 0,
			"reply_to_message_id": reply_to or None,
		}
	)
	doc.insert(ignore_permissions=True)
	return get_message(doc.name)


@frappe.whitelist(methods=["POST"])
def send_reaction(account: str, number: str, message_id: str, emoji: str = ""):
	"""React to a message. An empty emoji removes your reaction."""
	check_app_permission()
	validate_account(account)
	number = validate_number(number)
	if not frappe.db.exists("WhatsApp Message", {"message_id": message_id, "whatsapp_account": account}):
		frappe.throw(_("Message not found"))
	if not get_window(account, number)["open"]:
		frappe.throw(_("The 24-hour window is closed. Reactions can only be sent inside it."))

	doc = frappe.get_doc(
		{
			"doctype": "WhatsApp Message",
			"type": "Outgoing",
			"to": number,
			"whatsapp_account": account,
			"content_type": "reaction",
			"message": emoji,
			"reply_to_message_id": message_id,
		}
	)
	doc.insert(ignore_permissions=True)
	return {"message_id": message_id, "emoji": emoji}


def render_template(body: str, params) -> str:
	"""Fill {{1}}, {{2}}... in a template body. `params` is a list or its JSON."""
	if isinstance(params, str):
		try:
			params = json.loads(params)
		except ValueError:
			params = []
	if not isinstance(params, list):
		params = []
	for i, value in enumerate(params, start=1):
		body = re.sub(r"\{\{\s*%d\s*\}\}" % i, lambda _match, value=value: str(value), body)
	return body


def template_param_count(body: str | None) -> int:
	numbers = [int(n) for n in re.findall(r"\{\{\s*(\d+)\s*\}\}", body or "")]
	return max(numbers) if numbers else 0


@frappe.whitelist()
def get_templates(account: str):
	"""Approved templates, this account's own first.

	Templates linked to another account are listed too, with a note: on this
	site `WhatsApp Templates.whatsapp_account` does not always match the account
	the template was created under (templates of both accounts point at one),
	so filtering on it would hide templates that send fine. Meta rejects a
	template that is not in the account's business.
	"""
	check_app_permission()
	validate_account(account)
	templates = frappe.db.sql(
		"""
		SELECT name, template_name, actual_name, template, header, footer, header_type,
			language_code, category, status, sample, sample_values, whatsapp_account
		FROM `tabWhatsApp Templates`
		WHERE UPPER(IFNULL(status, '')) = 'APPROVED'
		ORDER BY (IFNULL(whatsapp_account, '') IN ('', %(account)s)) DESC, template_name ASC
		""",
		{"account": account},
		as_dict=True,
	)
	dynamic_buttons = set(
		frappe.get_all(
			"WhatsApp Button",
			filters={
				"parenttype": "WhatsApp Templates",
				"button_type": "Visit Website",
				"url_type": "Dynamic",
			},
			pluck="parent",
			ignore_permissions=True,
		)
	)
	for t in templates:
		t["param_count"] = template_param_count(t.template)
		t["other_account"] = t.whatsapp_account if t.whatsapp_account not in (None, "", account) else None
		t["unsupported_reason"] = None
		if t.name in dynamic_buttons:
			t["unsupported_reason"] = _("Has a dynamic website button, which needs a linked record")
		elif t["param_count"] and not t.sample_values:
			t["unsupported_reason"] = _("Has variables but no Sample Values in WhatsApp Templates")
	return templates


@frappe.whitelist(methods=["POST"])
def send_template(account: str, number: str, template: str, params=None, attach: str | None = None):
	"""Send an approved template. `params` is a list of body values, in order."""
	check_app_permission()
	validate_account(account)
	number = validate_number(number)

	tpl = frappe.get_doc("WhatsApp Templates", template)
	if (tpl.status or "").upper() != "APPROVED":
		frappe.throw(_("Template {0} is not approved").format(tpl.template_name))
	# tpl.whatsapp_account is not checked: see get_templates. Meta refuses a
	# template outside the account's business, and frappe_whatsapp shows that error.
	for button in tpl.buttons:
		if button.button_type == "Visit Website" and button.url_type == "Dynamic":
			frappe.throw(_("Templates with a dynamic website button need a linked record and cannot be sent here"))

	if isinstance(params, str):
		params = json.loads(params or "[]")
	params = [str(p).strip() for p in (params or [])]
	count = template_param_count(tpl.template)
	if count:
		if not tpl.sample_values:
			# frappe_whatsapp only sends body values when Sample Values is set
			frappe.throw(_("Template {0} has variables but no Sample Values").format(tpl.template_name))
		if len(params) < count or not all(params[:count]):
			frappe.throw(_("Fill all {0} template values").format(count))
	params = params[:count]

	if tpl.header_type == "DOCUMENT" and not attach:
		frappe.throw(_("This template needs a document header. Attach a file."))
	if tpl.header_type == "IMAGE" and not attach and not tpl.sample:
		frappe.throw(_("This template needs an image header. Attach an image."))

	# The rendered text is stored in `message` so the chat shows what was sent;
	# frappe_whatsapp's template path does not read it.
	rendered = render_template(tpl.template or "", params)

	doc = frappe.get_doc(
		{
			"doctype": "WhatsApp Message",
			"type": "Outgoing",
			"to": number,
			"whatsapp_account": account,
			"message_type": "Template",
			"use_template": 1,
			"template": tpl.name,
			"body_param": json.dumps({str(i): v for i, v in enumerate(params, start=1)}),
			"content_type": "text",
			"message": rendered,
			"attach": attach or None,
		}
	)
	doc.insert(ignore_permissions=True)
	return get_message(doc.name)


@frappe.whitelist(methods=["POST"])
def mark_read(account: str, number: str):
	"""Mark the chat's incoming messages read.

	With "Allow Auto Read Receipt" on the WhatsApp Account, one read receipt
	goes to Meta for the latest unread message (Meta then marks the earlier
	ones read too). Either way every unread message gets the local
	"marked as read" status, so the unread count works with the setting off.
	"""
	check_app_permission()
	validate_account(account)
	number = validate_number(number)

	unread = frappe.db.sql(
		f"""
		SELECT m.name
		FROM `tabWhatsApp Message` m
		WHERE m.whatsapp_account = %(account)s
			AND m.`type` = 'Incoming'
			AND IFNULL(m.content_type, 'text') != 'reaction'
			AND IFNULL(m.status, '') != %(read_status)s
			AND {number_sql()} = %(number)s
		ORDER BY m.creation DESC
		""",
		{"account": account, "number": number, "read_status": READ_STATUS},
		pluck=True,
	)
	if not unread:
		return 0

	if frappe.db.get_value("WhatsApp Account", account, "allow_auto_read_receipt"):
		try:
			latest = frappe.get_doc("WhatsApp Message", unread[0])
			if latest.message_id:
				# send_read_receipt() saves the message; agents have no write permission on it
				latest.flags.ignore_permissions = True
				latest.send_read_receipt()
		except Exception:
			frappe.log_error(title="TI WhatsApp: read receipt failed")

	frappe.db.set_value(
		"WhatsApp Message", {"name": ["in", unread]}, "status", READ_STATUS, update_modified=False
	)
	publish("ti_whatsapp_read", {"account": account, "number": number})
	return len(unread)


@frappe.whitelist()
def get_agents():
	"""Users who can be assigned a chat. Empty when whatsapp_chat is not installed."""
	check_app_permission()
	if not is_whatsapp_chat_installed():
		return []
	return frappe.get_all(
		"User",
		filters={"name": ["in", get_agent_users()]},
		fields=["name", "full_name", "user_image"],
		order_by="full_name asc",
		ignore_permissions=True,
	)


@frappe.whitelist(methods=["POST"])
def assign_chat(account: str, number: str, user: str | None = None):
	"""Assign a chat to an agent through whatsapp_chat's WhatsApp Contact.

	whatsapp_chat keys contacts by number only, so the assignment applies to the
	number on every WhatsApp Account. An empty `user` unassigns the chat.
	"""
	check_app_permission()
	if not is_whatsapp_chat_installed():
		frappe.throw(_("Install the whatsapp_chat app to assign chats"))
	validate_account(account)
	number = validate_number(number)
	user = user or ""
	if user and user not in get_agent_users():
		frappe.throw(_("{0} is not a TI WhatsApp user").format(user))

	contacts = [
		row.name
		for row in frappe.get_all("WhatsApp Contact", fields=["name", "mobile_no"], ignore_permissions=True)
		if normalize_number(row.mobile_no) == number
	]
	if contacts:
		for name in contacts:
			frappe.db.set_value("WhatsApp Contact", name, "email", user)
	else:
		frappe.get_doc(
			{
				"doctype": "WhatsApp Contact",
				"contact_name": get_profile_names([number]).get(number) or number,
				"mobile_no": number,
				"email": user,
			}
		).insert(ignore_permissions=True)

	publish("ti_whatsapp_assign", {"account": account, "number": number, "assigned_to": user or None})
	return user or None
