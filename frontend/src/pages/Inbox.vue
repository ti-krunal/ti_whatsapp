<template>
  <div class="flex h-full overflow-hidden">
    <!-- chat list -->
    <aside
      class="h-full w-full flex-col border-r border-wa-border bg-white md:flex md:w-[380px] md:min-w-[320px] lg:w-[420px]"
      :class="number ? 'hidden' : 'flex'"
    >
      <ChatList
        :chats="chats"
        :loading="chatsLoading"
        :has-more="chatsHasMore"
        :active-number="number"
        v-model:search="search"
        v-model:agent="agent"
        @select-account="selectAccount"
        @open="openChat"
        @load-more="loadChats(true)"
        @new-chat="showNewChat = true"
      />
    </aside>

    <!-- open chat -->
    <main class="h-full min-w-0 flex-1" :class="number ? 'flex' : 'hidden md:flex'">
      <ChatView
        v-if="state.account && number"
        :key="state.account + ':' + number"
        :account="state.account"
        :number="number"
        @read="onRead"
        @back="router.push({ name: 'Inbox', params: { account: state.account } })"
      />
      <div v-else class="flex w-full flex-col items-center justify-center gap-4 border-b-[6px] border-wa-accent bg-wa-panel px-8 text-center">
        <div class="rounded-full bg-white p-6 text-wa-accent shadow-sm">
          <Icon name="message" :size="56" :stroke-width="1.5" />
        </div>
        <h1 class="text-3xl font-light text-wa-text">TI WhatsApp</h1>
        <p class="max-w-md text-sm text-wa-muted">
          Send and receive WhatsApp messages for your team. Pick a chat on the left, or start a new
          one with an approved template.
        </p>
        <p v-if="!state.accounts.length && !accountsLoading" class="text-sm text-red-600">
          No active WhatsApp Account found. Set one up in WhatsApp Account first.
        </p>
      </div>
    </main>

    <TemplateDialog
      v-if="state.account"
      v-model="showNewChat"
      :account="state.account"
      new-chat
      @sent="onNewChatSent"
    />
  </div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import ChatList from '@/components/ChatList.vue'
import ChatView from '@/components/ChatView.vue'
import TemplateDialog from '@/components/TemplateDialog.vue'
import Icon from '@/components/Icon.vue'
import { api, errorText } from '@/api'
import { state, toast } from '@/store'
import { useSocket } from '@/socket'

const route = useRoute()
const router = useRouter()

const PAGE = 50
const chats = ref([])
const chatsLoading = ref(false)
const chatsHasMore = ref(false)
const accountsLoading = ref(true)
const search = ref('')
const agent = ref('')
const number = ref(null)
const showNewChat = ref(false)

let loadToken = 0

async function loadChats(more = false) {
  if (!state.account) return
  const token = ++loadToken
  chatsLoading.value = true
  try {
    const rows = await api.getChats({
      account: state.account,
      search: search.value || undefined,
      agent: agent.value || undefined,
      start: more ? chats.value.length : 0,
      page_length: PAGE,
    })
    if (token !== loadToken) return
    chats.value = more ? [...chats.value, ...rows] : rows
    chatsHasMore.value = rows.length === PAGE
  } catch (e) {
    toast(errorText(e))
  } finally {
    if (token === loadToken) chatsLoading.value = false
  }
}

function selectAccount(account) {
  if (account === state.account) return
  router.push({ name: 'Inbox', params: { account } })
}

function openChat(chat) {
  router.push({ name: 'Inbox', params: { account: state.account, number: chat.number } })
}

function onNewChatSent({ number: newNumber }) {
  showNewChat.value = false
  loadChats()
  router.push({ name: 'Inbox', params: { account: state.account, number: newNumber } })
}

// keep state.account / number in step with the URL
watch(
  () => [route.params.account, route.params.number, state.accounts.length],
  ([account, chatNumber]) => {
    if (!state.accounts.length) return
    const known = state.accounts.find((a) => a.name === account)
    if (!known) {
      const saved = localStorage.getItem('ti_whatsapp:account')
      const fallback =
        state.accounts.find((a) => a.name === saved) ||
        state.accounts.find((a) => a.is_default_incoming) ||
        state.accounts[0]
      router.replace({ name: 'Inbox', params: { account: fallback.name } })
      return
    }
    number.value = chatNumber || null
    if (state.account !== account) {
      state.account = account
      localStorage.setItem('ti_whatsapp:account', account)
      chats.value = []
      loadChats()
    }
  },
  { immediate: true },
)

let searchTimer
watch(search, () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => loadChats(), 300)
})
watch(agent, () => loadChats())

// realtime
function onMessage({ account, number: chatNumber, message }) {
  if (account !== state.account) return
  const index = chats.value.findIndex((c) => c.number === chatNumber)
  if (index === -1) {
    // a chat not in the loaded list (new number, or outside the filter/page)
    if (!search.value) loadChats()
    return
  }
  const chat = chats.value[index]
  const last = chat.last_message
  if (last && last.name === message.name) {
    chat.last_message = { ...last, ...message }
    return
  }
  if (last && message.creation < last.creation) return // an older message changed
  chat.last_message = message
  chat.last_time = message.creation
  if (
    message.type === 'Incoming' &&
    message.content_type !== 'reaction' &&
    chatNumber !== number.value
  ) {
    chat.unread = (chat.unread || 0) + 1
  }
  chats.value.splice(index, 1)
  chats.value.unshift(chat)
}

function onRead({ account, number: chatNumber }) {
  if (account !== state.account) return
  const chat = chats.value.find((c) => c.number === chatNumber)
  if (chat) chat.unread = 0
}

function onAssign({ number: chatNumber, assigned_to }) {
  const chat = chats.value.find((c) => c.number === chatNumber)
  if (!chat) return
  chat.assigned_to = assigned_to
  if (agent.value) loadChats()
}

onMounted(async () => {
  const socket = useSocket()
  socket.on('ti_whatsapp_message', onMessage)
  socket.on('ti_whatsapp_read', onRead)
  socket.on('ti_whatsapp_assign', onAssign)
  // a reconnect may have missed events: reload the list
  socket.io.on('reconnect', () => loadChats())

  try {
    const [accounts, agents] = await Promise.all([api.getAccounts(), api.getAgents()])
    state.agents = agents
    state.accounts = accounts
  } catch (e) {
    toast(errorText(e))
  } finally {
    accountsLoading.value = false
  }
})

onBeforeUnmount(() => {
  const socket = useSocket()
  socket.off('ti_whatsapp_message', onMessage)
  socket.off('ti_whatsapp_read', onRead)
  socket.off('ti_whatsapp_assign', onAssign)
})
</script>
