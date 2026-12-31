import frappe
from frappe import _

from ti_whatsapp.api import is_whatsapp_chat_installed
from ti_whatsapp.permissions import check_app_permission

no_cache = 1


def get_context(context):
	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = "/login?redirect-to=/ti-whatsapp"
		redirect = frappe.Redirect()
		redirect.http_status_code = 302
		raise redirect

	check_app_permission()
	context.boot = get_boot()
	return context


@frappe.whitelist(methods=["POST"])
def get_context_for_dev():
	"""Boot data for the Vite dev server (developer mode only)."""
	if not frappe.conf.developer_mode:
		frappe.throw(_("This method is only meant for developer mode"))
	check_app_permission()
	return get_boot()


def get_boot():
	user = frappe.session.user
	return frappe._dict(
		{
			"frappe_version": frappe.__version__,
			"site_name": frappe.local.site,
			"socketio_port": frappe.conf.socketio_port,
			"csrf_token": frappe.sessions.get_csrf_token(),
			"session_user": user,
			"session_user_fullname": frappe.utils.get_fullname(user),
			"whatsapp_chat_installed": is_whatsapp_chat_installed(),
		}
	)
