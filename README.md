## TI WhatsApp (`ti_whatsapp`)

A standalone, WhatsApp Web style inbox for Frappe v16, built on the
[frappe_whatsapp](https://github.com/shridarpatil/frappe_whatsapp) app.

Owned and maintained by **Toshal Infotech**. Author: **Krunal Jariwala** (krunal@toshalinfotech.com).

The app opens at **`/ti-whatsapp`** (not `/whatsapp`, which the official `frappe/whatsapp` app uses),
and has a tile on the Desk apps screen.

### What it does

- Chat list per WhatsApp Account, newest first, with search by name or number, unread count,
  last message preview and time.
- Conversation view with date separators, loading older messages as you scroll up.
- Send text, emoji, images, videos, audio files and documents.
- Reply to a message (quote), and react to a message.
- Sent, delivered and read ticks, from the status Meta sends to the frappe_whatsapp webhook.
- Record and send voice messages (OGG/Opus, encoded in the browser).
- Send an approved template when the 24-hour window is closed, and start a new chat with any number.
- An account switcher when there is more than one active WhatsApp Account.
- When `whatsapp_chat` is installed: filter chats by agent (All, Unassigned, one agent) and assign a
  chat to an agent. The assignment is stored in `WhatsApp Contact.email`, the same field
  `whatsapp_chat` uses.
- Live updates over Socket.IO, and a mobile layout installable as a PWA.

### How it works

TI WhatsApp has **no doctypes of its own**. It reads and writes only frappe_whatsapp records:

| Need | frappe_whatsapp record |
|------|------------------------|
| Messages and chats | `WhatsApp Message` (a chat = one account + one number) |
| Chat names | `WhatsApp Profiles.profile_name` |
| Accounts | `WhatsApp Account` (status Active) |
| Templates | `WhatsApp Templates` (status APPROVED) |
| Agent assignment (optional) | `WhatsApp Contact.email` from `whatsapp_chat` |

Sending inserts an Outgoing `WhatsApp Message`; frappe_whatsapp's `before_insert` sends it to Meta.
A `doc_events` hook on `WhatsApp Message.on_update` pushes every new message and status change to the
open inbox tabs, because frappe_whatsapp only publishes realtime events for flow responses.

**Unread and read receipts.** Opening a chat marks its incoming messages `marked as read`. When the
WhatsApp Account has **Allow Auto Read Receipt** on, one read receipt also goes to Meta for the latest
unread message, so the customer sees blue ticks. With it off, only the local status changes.

### Who can use it

Users with the **TI WhatsApp Agent** role (created on install) or **System Manager**. Everyone sees every
chat. The frappe_whatsapp doctypes keep their own permissions (System Manager only): TI WhatsApp checks
the role in its own API and then reads and writes those records itself.

### Media: what Meta needs

frappe_whatsapp sends Meta a **link** to each outgoing file (`site URL + file URL`), and Meta downloads it.
So:

- files sent from TI WhatsApp are uploaded as **public** files;
- the site must be reachable from the internet over HTTPS. A local site such as `ticrm.local` cannot
  send media or voice messages; text and templates work.

### Installation

```bash
cd ~/frappe-bench-16
bench get-app ti_whatsapp   # or place the app in apps/
bench --site <site> install-app ti_whatsapp
bench build --app ti_whatsapp
```

Requires `frappe_whatsapp`. Node.js 24 (the version Frappe 16 requires) builds the frontend.

### Development

```bash
cd apps/ti_whatsapp/frontend
yarn install
yarn dev        # needs developer_mode on the site
yarn build      # writes ti_whatsapp/public/frontend and ti_whatsapp/www/ti_whatsapp.html
```

### License

MIT
