"""Push WhatsApp Message changes to open TI WhatsApp tabs.

frappe_whatsapp publishes no realtime event for normal messages, so this
`on_update` hook (run on insert and on every save, such as a status update
from the webhook) sends one to every TI WhatsApp user.
"""

import frappe

from ti_whatsapp.api import message_to_dict, publish


def on_message_update(doc, method=None):
	if not doc.whatsapp_account:
		return
	try:
		message = message_to_dict(doc)
		publish(
			"ti_whatsapp_message",
			{"account": doc.whatsapp_account, "number": message["number"], "message": message},
		)
	except Exception:
		# never block the webhook or a send because of a realtime failure
		frappe.log_error(title="TI WhatsApp: realtime publish failed")
