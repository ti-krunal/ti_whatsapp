<template>
  <div class="flex h-full w-full flex-col">
    <!-- header -->
    <header class="flex h-[60px] shrink-0 items-center gap-3 border-l border-wa-border bg-wa-panel px-3 md:px-4">
      <button class="rounded-full p-1.5 text-wa-muted hover:bg-black/5 md:hidden" @click="$emit('back')">
        <Icon name="arrowLeft" />
      </button>
      <Avatar :name="chat?.title || '+' + number" :color-key="number" :size="40" />
      <div class="min-w-0 flex-1">
        <div class="truncate font-medium text-wa-text">{{ chat?.title || '+' + number }}</div>
        <div class="truncate text-xs text-wa-muted">
          <template v-if="chat?.profile_name">+{{ number }} · </template>
          <template v-if="chat?.window?.open">
            Replies open until {{ windowUntil }}
          </template>
          <template v-else-if="chat">24-hour window closed</template>
        </div>
      </div>
      <div v-if="state.whatsappChatInstalled" class="flex items-center gap-1.5">
        <Icon name="user" :size="16" class="hidden text-wa-muted sm:block" />
        <select
          class="max-w-[150px] rounded-md border-wa-border bg-white py-1 text-sm focus:border-wa-accent focus:ring-wa-accent"
          :value="chat?.assigned_to || ''"
          title="Assigned agent"
          :disabled="assigning || !chat"
          @change="assign($event.target.value)"
        >
          <option value="">Unassigned</option>
          <option v-for="a in state.agents" :key="a.name" :value="a.name">
            {{ a.full_name || a.name }}
          </option>
        </select>
      </div>
    </header>

    <!-- messages -->
    <div class="relative min-h-0 flex-1">
      <div
        ref="scroller"
        class="wa-chat-bg wa-scroll absolute inset-0 overflow-y-auto px-3 py-2 md:px-[6%]"
        @scroll="onScroll"
      >
        <div v-if="loadingOlder" class="flex justify-center py-2 text-wa-muted">
          <Icon name="loader" class="animate-spin" />
        </div>
        <div v-if="loading" class="flex h-full items-center justify-center text-wa-muted">
          <Icon name="loader" :size="28" class="animate-spin" />
        </div>
        <template v-for="(item, i) in rows" :key="item.key">
          <div v-if="item.kind === 'day'" class="sticky top-1 z-10 my-2 flex justify-center">
            <span class="rounded-lg bg-white px-3 py-1 text-xs uppercase text-wa-muted shadow-sm">
              {{ item.label }}
            </span>
          </div>
          <MessageBubble
            v-else
            :message="item.message"
            :first-of-group="item.first"
            :highlight="highlighted === item.message.message_id"
            :can-act="Boolean(chat?.window?.open)"
            :data-message-id="item.message.message_id"
            @reply="replyTo = item.message"
            @react="(emoji) => react(item.message, emoji)"
            @jump="jumpTo"
          />
        </template>
      </div>
      <button
        v-if="!atBottom"
        class="absolute bottom-4 right-4 rounded-full bg-white p-2 text-wa-muted shadow-md hover:text-wa-text"
        title="Scroll to latest"
        @click="scrollToBottom(true)"
      >
        <Icon name="arrowDown" />
      </button>
    </div>

    <!-- composer -->
    <Composer
      v-if="chat?.window?.open"
      :reply-to="replyTo"
      :disabled="loading"
      @cancel-reply="replyTo = null"
      @send-text="sendText"
      @send-file="sendFile"
      @send-template="showTemplate = true"
    />
    <div v-else-if="chat" class="flex shrink-0 flex-col items-center gap-2 bg-wa-panel px-4 py-3 text-center sm:flex-row sm:text-left">
      <Icon name="lock" :size="18" class="shrink-0 text-wa-muted" />
      <p class="flex-1 text-sm text-wa-muted">
        The customer has not written in the last 24 hours. WhatsApp only lets you send an approved
        template until they reply.
      </p>
      <button
        class="shrink-0 rounded-full bg-wa-accent px-4 py-2 text-sm font-medium text-white hover:bg-wa-accent-dark"
        @click="showTemplate = true"
      >
        Send template
      </button>
    </div>

    <TemplateDialog
      v-model="showTemplate"
      :account="account"
      :number="number"
      @sent="onTemplateSent"
    />
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import dayjs from 'dayjs'
import Avatar from './Avatar.vue'
import Composer from './Composer.vue'
import Icon from './Icon.vue'
import MessageBubble from './MessageBubble.vue'
import TemplateDialog from './TemplateDialog.vue'
import { api, errorText, uploadFile } from '@/api'
import { state, toast } from '@/store'
import { useSocket } from '@/socket'
import { dayKey, dayLabel, toDate } from '@/utils'

const props = defineProps({
  account: { type: String, required: true },
  number: { type: String, required: true },
})
const emit = defineEmits(['back', 'read'])

const chat = ref(null)
const messages = ref([])
const hasMore = ref(false)
const loading = ref(true)
const loadingOlder = ref(false)
const replyTo = ref(null)
const showTemplate = ref(false)
const assigning = ref(false)
const highlighted = ref(null)
const scroller = ref(null)
const atBottom = ref(true)

let tempId = 0

const windowUntil = computed(() => {
  const d = toDate(chat.value?.window?.expires_at)
  return d ? d.format('D MMM, HH:mm') : ''
})

// messages with day separators; `first` marks the first bubble of a run by one side
const rows = computed(() => {
  const out = []
  let lastDay = null
  let lastType = null
  for (const m of messages.value) {
    const key = dayKey(m.creation)
    if (key !== lastDay) {
      out.push({ kind: 'day', key: 'day-' + key, label: dayLabel(m.creation) })
      lastDay = key
      lastType = null
    }
    out.push({ kind: 'message', key: m.name, message: m, first: m.type !== lastType })
    lastType = m.type
  }
  return out
})

function byMessageId(id) {
  return id ? messages.value.find((m) => m.message_id === id) : null
}

async function load() {
  loading.value = true
  try {
    const [info, page] = await Promise.all([
      api.getChat(props.account, props.number),
      api.getMessages(props.account, props.number),
    ])
    chat.value = info
    messages.value = page.messages
    hasMore.value = page.has_more
  } catch (e) {
    toast(errorText(e))
  } finally {
    loading.value = false
  }
  await nextTick()
  scrollToBottom()
  markRead()
}

async function loadOlder() {
  if (loadingOlder.value || !hasMore.value || !messages.value.length) return
  loadingOlder.value = true
  const el = scroller.value
  const before = el.scrollHeight
  try {
    const page = await api.getMessages(props.account, props.number, messages.value[0].creation)
    const known = new Set(messages.value.map((m) => m.name))
    messages.value = [...page.messages.filter((m) => !known.has(m.name)), ...messages.value]
    hasMore.value = page.has_more
    await nextTick()
    el.scrollTop += el.scrollHeight - before
  } catch (e) {
    toast(errorText(e))
  } finally {
    loadingOlder.value = false
  }
}

function onScroll() {
  const el = scroller.value
  if (!el) return
  atBottom.value = el.scrollTop + el.clientHeight > el.scrollHeight - 80
  if (el.scrollTop < 80) loadOlder()
}

function scrollToBottom(smooth = false) {
  const el = scroller.value
  if (!el) return
  el.scrollTo({ top: el.scrollHeight, behavior: smooth ? 'smooth' : 'auto' })
  atBottom.value = true
}

async function jumpTo(messageId) {
  const el = scroller.value?.querySelector(`[data-message-id="${CSS.escape(messageId)}"]`)
  if (!el) {
    toast('That message is further up. Scroll up to load it.', 'info')
    return
  }
  el.scrollIntoView({ behavior: 'smooth', block: 'center' })
  highlighted.value = messageId
  setTimeout(() => (highlighted.value = null), 1500)
}

let markTimer
function markRead() {
  clearTimeout(markTimer)
  markTimer = setTimeout(async () => {
    if (document.visibilityState !== 'visible') return
    try {
      await api.markRead(props.account, props.number)
      // clear the count here too: the chat list must not depend on the socket event
      emit('read', { account: props.account, number: props.number })
    } catch (e) {
      toast('Could not mark the chat as read: ' + errorText(e))
    }
  }, 400)
}

async function refreshChat() {
  try {
    chat.value = await api.getChat(props.account, props.number)
  } catch {
    /* header keeps the old data */
  }
}

// ---- sending -------------------------------------------------------------

function addTemp(fields) {
  const temp = {
    name: `temp-${++tempId}`,
    type: 'Outgoing',
    status: '',
    // browser time, only until the server copy replaces it
    creation: dayjs().format('YYYY-MM-DD HH:mm:ss'),
    is_reply: fields.reply_to ? 1 : 0,
    quoted: fields.reply_to ? byMessageId(fields.reply_to) : null,
    reactions: [],
    sender_name: state.userFullname,
    ...fields,
  }
  messages.value.push(temp)
  nextTick(() => scrollToBottom(true))
  return temp
}

function settle(temp, real) {
  const i = messages.value.findIndex((m) => m.name === temp.name)
  if (i === -1) return
  if (messages.value.some((m) => m.name === real.name)) {
    messages.value.splice(i, 1) // the realtime event got here first
  } else {
    messages.value.splice(i, 1, real)
  }
}

function fail(temp, error) {
  const m = messages.value.find((x) => x.name === temp.name)
  if (m) {
    m.status = 'failed'
    m.error = errorText(error)
  }
  toast(errorText(error))
}

async function sendText(text) {
  const reply = replyTo.value
  replyTo.value = null
  const temp = addTemp({ content_type: 'text', message: text, reply_to: reply?.message_id })
  try {
    const real = await api.sendMessage({
      account: props.account,
      number: props.number,
      message: text,
      content_type: 'text',
      reply_to: reply?.message_id,
    })
    settle(temp, real)
  } catch (e) {
    fail(temp, e)
  }
}

async function sendFile({ file, kind, caption }) {
  const reply = replyTo.value
  replyTo.value = null
  const preview = URL.createObjectURL(file)
  const temp = addTemp({
    content_type: kind,
    message: caption,
    attach: preview,
    reply_to: reply?.message_id,
    uploading: true,
  })
  try {
    const url = await uploadFile(file)
    const real = await api.sendMessage({
      account: props.account,
      number: props.number,
      message: caption || undefined,
      content_type: kind,
      attach: url,
      reply_to: reply?.message_id,
    })
    settle(temp, real)
  } catch (e) {
    fail(temp, e)
  } finally {
    const m = messages.value.find((x) => x.name === temp.name)
    if (m) m.uploading = false
  }
}

async function react(message, emoji) {
  const mine = message.reactions.find((r) => r.from_me)
  const next = mine?.emoji === emoji ? '' : emoji // same emoji again removes it
  try {
    await api.sendReaction(props.account, props.number, message.message_id, next)
    applyReaction(message.message_id, next, true)
  } catch (e) {
    toast(errorText(e))
  }
}

function applyReaction(messageId, emoji, fromMe) {
  const target = byMessageId(messageId)
  if (!target) return
  const others = target.reactions.filter((r) => r.from_me !== fromMe)
  target.reactions = emoji ? [...others, { emoji, from_me: fromMe }] : others
}

function onTemplateSent(real) {
  showTemplate.value = false
  if (real && !messages.value.some((m) => m.name === real.name)) messages.value.push(real)
  nextTick(() => scrollToBottom(true))
}

async function assign(user) {
  assigning.value = true
  try {
    const assigned = await api.assignChat(props.account, props.number, user || '')
    chat.value.assigned_to = assigned
  } catch (e) {
    toast(errorText(e))
  } finally {
    assigning.value = false
  }
}

// ---- realtime ------------------------------------------------------------

function onMessage({ account, number, message }) {
  if (account !== props.account || number !== props.number) return
  if (message.content_type === 'reaction') {
    applyReaction(message.reply_to_message_id, message.message, message.type === 'Outgoing')
    return
  }
  const existing = messages.value.find((m) => m.name === message.name)
  if (existing) {
    // a status change or an attachment that arrived after the insert
    Object.assign(existing, message, { quoted: existing.quoted, reactions: existing.reactions })
    return
  }
  const wasAtBottom = atBottom.value
  messages.value.push({
    ...message,
    quoted: message.is_reply ? byMessageId(message.reply_to_message_id) : null,
    reactions: [],
  })
  if (message.type === 'Incoming') {
    refreshChat() // the 24-hour window opens again
    markRead()
  }
  if (wasAtBottom || message.type === 'Outgoing') nextTick(() => scrollToBottom(true))
}

function onAssign({ number, assigned_to }) {
  if (number === props.number && chat.value) chat.value.assigned_to = assigned_to
}

function onVisible() {
  if (document.visibilityState === 'visible') markRead()
}

onMounted(() => {
  const socket = useSocket()
  socket.on('ti_whatsapp_message', onMessage)
  socket.on('ti_whatsapp_assign', onAssign)
  document.addEventListener('visibilitychange', onVisible)
  load()
})

onBeforeUnmount(() => {
  const socket = useSocket()
  socket.off('ti_whatsapp_message', onMessage)
  socket.off('ti_whatsapp_assign', onAssign)
  document.removeEventListener('visibilitychange', onVisible)
  clearTimeout(markTimer)
})
</script>
