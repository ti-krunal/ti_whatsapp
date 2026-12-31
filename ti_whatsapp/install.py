import frappe

from ti_whatsapp.permissions import AGENT_ROLE


def after_install():
	ensure_agent_role()


def after_migrate():
	ensure_agent_role()


def ensure_agent_role():
	"""Create the role that lets a user open TI WhatsApp."""
	if frappe.db.exists("Role", AGENT_ROLE):
		return
	frappe.get_doc(
		{
			"doctype": "Role",
			"role_name": AGENT_ROLE,
			"desk_access": 1,
		}
	).insert(ignore_permissions=True)
