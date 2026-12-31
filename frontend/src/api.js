import { call } from 'frappe-ui'

const API = 'ti_whatsapp.api.'

export const api = {
  getAccounts: () => call(API + 'get_accounts'),
  getChats: (args) => call(API + 'get_chats', args),
  getChat: (account, number) => call(API + 'get_chat', { account, number }),
  getMessages: (account, number, before) =>
    call(API + 'get_messages', { account, number, before }),
  sendMessage: (args) => call(API + 'send_message', args),
  sendReaction: (account, number, message_id, emoji) =>
    call(API + 'send_reaction', { account, number, message_id, emoji }),
  getTemplates: (account) => call(API + 'get_templates', { account }),
  sendTemplate: (args) =>
    call(API + 'send_template', { ...args, params: JSON.stringify(args.params || []) }),
  markRead: (account, number) => call(API + 'mark_read', { account, number }),
  getAgents: () => call(API + 'get_agents'),
  assignChat: (account, number, user) =>
    call(API + 'assign_chat', { account, number, user }),
}

/** Upload a file as a public File and return its file_url.
 *  Meta downloads outgoing media from this URL, so the file must be public
 *  and the site must be reachable over public HTTPS. */
export async function uploadFile(file) {
  const form = new FormData()
  form.append('file', file, file.name)
  form.append('is_private', '0')
  form.append('folder', 'Home')
  const response = await fetch('/api/method/upload_file', {
    method: 'POST',
    body: form,
    headers: {
      Accept: 'application/json',
      'X-Frappe-CSRF-Token': window.csrf_token,
    },
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok || !data.message?.file_url) {
    throw new Error(errorText(data) || 'Upload failed')
  }
  return data.message.file_url
}

/** Best readable text from a Frappe error response or thrown error. */
export function errorText(error) {
  if (!error) return ''
  const serverMessages = error._server_messages || error.data?._server_messages
  if (serverMessages) {
    try {
      const list = JSON.parse(serverMessages).map((m) => {
        try {
          return JSON.parse(m).message
        } catch {
          return m
        }
      })
      if (list.length) return stripTags(list.join('\n'))
    } catch {
      /* fall through */
    }
  }
  if (Array.isArray(error.messages) && error.messages.length) {
    return stripTags(error.messages.join('\n'))
  }
  return stripTags(error.exception || error.message || String(error))
}

function stripTags(text) {
  const div = document.createElement('div')
  div.innerHTML = text
  return div.textContent || ''
}
