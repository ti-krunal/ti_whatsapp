import dayjs from 'dayjs'

export const UNASSIGNED = '__unassigned__'

/** Frappe datetimes come as 'YYYY-MM-DD HH:mm:ss.ffffff' in the system time zone. */
export function toDate(value) {
  if (!value) return null
  return dayjs(String(value).replace(' ', 'T').slice(0, 23))
}

export function timeOf(value) {
  const d = toDate(value)
  return d ? d.format('HH:mm') : ''
}

/** Chat list time: 10:42 today, "Yesterday", weekday this week, else a date. */
export function listTime(value) {
  const d = toDate(value)
  if (!d) return ''
  const today = dayjs().startOf('day')
  if (d.isAfter(today)) return d.format('HH:mm')
  if (d.isAfter(today.subtract(1, 'day'))) return 'Yesterday'
  if (d.isAfter(today.subtract(6, 'day'))) return d.format('dddd')
  return d.format('DD/MM/YYYY')
}

/** Date separator label in the conversation. */
export function dayLabel(value) {
  const d = toDate(value)
  if (!d) return ''
  const today = dayjs().startOf('day')
  if (d.isAfter(today)) return 'Today'
  if (d.isAfter(today.subtract(1, 'day'))) return 'Yesterday'
  if (d.isAfter(today.subtract(6, 'day'))) return d.format('dddd')
  return d.format('D MMMM YYYY')
}

export function dayKey(value) {
  const d = toDate(value)
  return d ? d.format('YYYY-MM-DD') : ''
}

function escapeHtml(text) {
  return String(text)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}

/** WhatsApp text formatting on escaped text: *bold* _italic_ ~strike~ ```mono``` and links. */
export function formatText(text) {
  if (!text) return ''
  let html = escapeHtml(text)
  html = html.replace(/```([\s\S]+?)```/g, '<code>$1</code>')
  html = html.replace(/(^|[\s(])\*(\S(?:[^*\n]*\S)?)\*(?=$|[\s).,!?:;])/g, '$1<strong>$2</strong>')
  html = html.replace(/(^|[\s(])_(\S(?:[^_\n]*\S)?)_(?=$|[\s).,!?:;])/g, '$1<em>$2</em>')
  html = html.replace(/(^|[\s(])~(\S(?:[^~\n]*\S)?)~(?=$|[\s).,!?:;])/g, '$1<del>$2</del>')
  html = html.replace(
    /(https?:\/\/[^\s<]+[^\s<.,!?:;)'"])/g,
    '<a href="$1" target="_blank" rel="noopener noreferrer">$1</a>',
  )
  return html.replace(/\n/g, '<br>')
}

/** One-line preview of a message for the chat list and reply quotes. */
export function previewText(message) {
  if (!message) return ''
  const labels = {
    image: 'Photo',
    video: 'Video',
    audio: 'Audio',
    document: 'Document',
    location: 'Location',
    contact: 'Contact',
    order: 'Order',
    flow: 'Form response',
  }
  if (message.content_type === 'reaction') {
    return message.message ? `Reacted ${message.message}` : 'Removed a reaction'
  }
  const text = (message.message || '').replace(/<[^>]*>/g, '').trim()
  if (labels[message.content_type]) {
    return text ? `${labels[message.content_type]}: ${text}` : labels[message.content_type]
  }
  if (message.message_type === 'Template' && !text) {
    return `Template: ${message.template || ''}`
  }
  return text
}

/** Delivery state of an outgoing message, from WhatsApp Message.status. */
export function tickState(message) {
  const status = (message.status || '').toLowerCase()
  if (status === 'failed') return 'failed'
  if (status === 'read') return 'read'
  if (status === 'delivered') return 'delivered'
  if (status === 'sent' || status === 'success') return 'sent'
  return 'pending'
}

export function fileName(url) {
  if (!url) return ''
  try {
    return decodeURIComponent(url.split('?')[0].split('/').pop())
  } catch {
    return url.split('/').pop()
  }
}

// Meta Cloud API media rules (type and size limit per kind).
const MEDIA_RULES = {
  image: { types: ['image/jpeg', 'image/png'], max: 5 },
  video: { types: ['video/mp4', 'video/3gpp'], max: 16 },
  audio: {
    types: ['audio/aac', 'audio/mp4', 'audio/mpeg', 'audio/amr', 'audio/ogg'],
    max: 16,
  },
}

/** Which content_type a picked file is sent as, or an error text. */
export function mediaKind(file) {
  for (const [kind, rule] of Object.entries(MEDIA_RULES)) {
    if (rule.types.includes(file.type)) {
      if (file.size > rule.max * 1024 * 1024) {
        return { error: `${kind} files can be at most ${rule.max} MB` }
      }
      return { kind }
    }
  }
  if (file.size > 100 * 1024 * 1024) {
    return { error: 'Documents can be at most 100 MB' }
  }
  return { kind: 'document' }
}

export function initials(name) {
  if (!name) return '?'
  if (name.startsWith('+')) return '#'
  const parts = name.trim().split(/\s+/)
  return ((parts[0]?.[0] || '') + (parts[1]?.[0] || '')).toUpperCase() || '?'
}

const AVATAR_COLORS = ['#25a18e', '#6b7fd7', '#e5739d', '#f29e4c', '#3fa7d6', '#8e6c88', '#59a96a']

export function avatarColor(key) {
  let hash = 0
  for (const ch of String(key || '')) hash = (hash * 31 + ch.charCodeAt(0)) >>> 0
  return AVATAR_COLORS[hash % AVATAR_COLORS.length]
}

export function templateParamCount(body) {
  const numbers = [...String(body || '').matchAll(/\{\{\s*(\d+)\s*\}\}/g)].map((m) => Number(m[1]))
  return numbers.length ? Math.max(...numbers) : 0
}
