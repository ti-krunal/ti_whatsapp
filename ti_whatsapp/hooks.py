app_name = "ti_whatsapp"
app_title = "TI WhatsApp"
app_publisher = "Toshal Infotech"
app_description = "TI WhatsApp is a standalone WhatsApp Web style inbox for Frappe, built on the frappe_whatsapp app."
app_email = "krunal@toshalinfotech.com"
app_license = "mit"
app_logo_url = "/assets/ti_whatsapp/images/logo.svg"
app_icon_url = "/assets/ti_whatsapp/images/logo.svg"

# Apps
# ------------------
# Every doctype this app reads and writes (WhatsApp Message, WhatsApp Account,
# WhatsApp Templates, WhatsApp Profiles) belongs to frappe_whatsapp.
# whatsapp_chat is optional: when it is installed, chats can be assigned to agents.
required_apps = ["frappe_whatsapp"]

add_to_apps_screen = [
	{
		"name": "ti_whatsapp",
		"logo": "/assets/ti_whatsapp/images/logo.svg",
		"title": "TI WhatsApp",
		"route": "/ti-whatsapp",
		"has_permission": "ti_whatsapp.permissions.has_app_permission",
	}
]

# The single page app lives at /ti-whatsapp (not /whatsapp, which the official
# frappe/whatsapp app uses).
website_route_rules = [
	{"from_route": "/ti-whatsapp", "to_route": "ti_whatsapp"},
	{"from_route": "/ti-whatsapp/<path:app_path>", "to_route": "ti_whatsapp"},
]

# Installation
# ------------
after_install = "ti_whatsapp.install.after_install"
after_migrate = "ti_whatsapp.install.after_migrate"

# Document Events
# ---------------
# frappe_whatsapp sends no realtime event for normal messages, so the inbox
# pushes its own on every insert and status change.
doc_events = {
	"WhatsApp Message": {
		"on_update": "ti_whatsapp.realtime.on_message_update",
	}
}
