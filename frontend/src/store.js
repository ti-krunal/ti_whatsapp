import { reactive } from 'vue'

export const state = reactive({
  user: window.session_user,
  userFullname: window.session_user_fullname,
  whatsappChatInstalled: Boolean(window.whatsapp_chat_installed),
  accounts: [],
  account: null,
  agents: [],
  toasts: [],
})

let toastId = 0

export function toast(text, kind = 'error') {
  if (!text) return
  const id = ++toastId
  state.toasts.push({ id, text, kind })
  setTimeout(() => {
    const i = state.toasts.findIndex((t) => t.id === id)
    if (i !== -1) state.toasts.splice(i, 1)
  }, 6000)
}

export function agentName(user) {
  if (!user) return ''
  const agent = state.agents.find((a) => a.name === user)
  return agent?.full_name || user
}
