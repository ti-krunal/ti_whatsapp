"""Who may use TI WhatsApp.

The frappe_whatsapp doctypes give permissions to System Manager only, and this
app does not change them. Instead every TI WhatsApp endpoint checks the role
below itself and then reads or writes the frappe_whatsapp records with
ignore_permissions.
"""

import frappe
from frappe import _

AGENT_ROLE = "TI WhatsApp Agent"
ALLOWED_ROLES = ("System Manager", AGENT_ROLE)


def has_app_permission(user: str | None = None) -> bool:
	user = user or frappe.session.user
	if user == "Guest":
		return False
	if user == "Administrator":
		return True
	return bool(set(frappe.get_roles(user)) & set(ALLOWED_ROLES))


def check_app_permission():
	if not has_app_permission():
		frappe.throw(_("You are not permitted to use TI WhatsApp"), frappe.PermissionError)


AGENT_USERS_CACHE_KEY = "ti_whatsapp:agent_users"


def get_agent_users() -> list[str]:
	"""Enabled users who may use the app (Administrator included).

	Cached for 60 seconds: it runs for every WhatsApp Message save, so a
	role change reaches realtime updates within a minute.
	"""
	cached = frappe.cache.get_value(AGENT_USERS_CACHE_KEY)
	if cached is not None:
		return cached
	users = frappe.get_all(
		"Has Role",
		filters={"role": ["in", ALLOWED_ROLES], "parenttype": "User"},
		pluck="parent",
		distinct=True,
		ignore_permissions=True,
	)
	users = set(users) | {"Administrator"}
	enabled = frappe.get_all(
		"User",
		filters={"name": ["in", list(users)], "enabled": 1},
		pluck="name",
		ignore_permissions=True,
	)
	frappe.cache.set_value(AGENT_USERS_CACHE_KEY, enabled, expires_in_sec=60)
	return enabled
