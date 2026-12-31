<template>
  <div class="flex h-full w-full flex-col">
    <!-- header -->
    <header class="flex h-[60px] shrink-0 items-center gap-2 bg-wa-panel px-4">
      <Avatar :name="state.userFullname" :color-key="state.user" :size="40" />
      <div class="relative min-w-0 flex-1">
        <select
          class="w-full truncate rounded-md border-0 bg-transparent py-1 pl-1 pr-7 text-sm font-medium text-wa-text focus:ring-1 focus:ring-wa-accent"
          :value="state.account"
          title="WhatsApp Account"
          @change="$emit('select-account', $event.target.value)"
        >
          <option v-for="a in state.accounts" :key="a.name" :value="a.name">
            {{ a.account_name || a.name }}
          </option>
        </select>
      </div>
      <button
        class="rounded-full p-2 text-wa-muted hover:bg-black/5"
        title="New chat"
        :disabled="!state.account"
        @click="$emit('new-chat')"
      >
        <Icon name="newChat" />
      </button>
      <AppSwitcher />
    </header>

    <!-- search and agent filter -->
    <div class="flex shrink-0 flex-col gap-2 border-b border-wa-border px-3 py-2">
      <label class="flex items-center gap-3 rounded-lg bg-wa-panel px-3 py-1.5">
        <Icon name="search" :size="16" class="text-wa-muted" />
        <input
          :value="search"
          type="search"
          placeholder="Search name or number"
          class="w-full border-0 bg-transparent p-0 text-sm placeholder:text-wa-muted focus:ring-0"
          @input="$emit('update:search', $event.target.value)"
        />
      </label>
      <div v-if="state.whatsappChatInstalled" class="flex items-center gap-2">
        <Icon name="users" :size="16" class="text-wa-muted" />
        <select
          :value="agent"
          class="flex-1 rounded-md border-wa-border bg-white py-1 text-sm focus:border-wa-accent focus:ring-wa-accent"
          title="Show chats of"
          @change="$emit('update:agent', $event.target.value)"
        >
          <option value="">All chats</option>
          <option :value="UNASSIGNED">Unassigned</option>
          <option v-for="a in state.agents" :key="a.name" :value="a.name">
            {{ a.full_name || a.name }}{{ a.name === state.user ? ' (me)' : '' }}
          </option>
        </select>
      </div>
    </div>

    <!-- list -->
    <div ref="scroller" class="wa-scroll min-h-0 flex-1 overflow-y-auto" @scroll="onScroll">
      <button
        v-for="chat in chats"
        :key="chat.number"
        class="flex w-full items-center gap-3 px-3 text-left hover:bg-wa-panel"
        :class="chat.number === activeNumber ? 'bg-[#f0f2f5]' : ''"
        @click="$emit('open', chat)"
      >
        <Avatar :name="chat.title" :color-key="chat.number" :size="49" />
        <div class="min-w-0 flex-1 border-b border-wa-border py-3">
          <div class="flex items-baseline gap-2">
            <span class="flex-1 truncate text-[17px] text-wa-text">{{ chat.title }}</span>
            <span class="shrink-0 text-xs" :class="chat.unread ? 'text-wa-accent' : 'text-wa-muted'">
              {{ listTime(chat.last_time) }}
            </span>
          </div>
          <div class="mt-0.5 flex items-center gap-1 text-sm text-wa-muted">
            <Ticks
              v-if="chat.last_message?.type === 'Outgoing' && chat.last_message.content_type !== 'reaction'"
              :message="chat.last_message"
            />
            <span class="flex-1 truncate">{{ previewText(chat.last_message) }}</span>
            <span
              v-if="state.whatsappChatInstalled && chat.assigned_to"
              class="max-w-[90px] shrink-0 truncate rounded bg-wa-panel px-1.5 text-[11px]"
              :title="'Assigned to ' + agentName(chat.assigned_to)"
            >
              {{ agentName(chat.assigned_to) }}
            </span>
            <span
              v-if="chat.unread"
              class="flex h-5 min-w-[20px] shrink-0 items-center justify-center rounded-full bg-wa-accent px-1.5 text-xs font-medium text-white"
            >
              {{ chat.unread }}
            </span>
          </div>
        </div>
      </button>

      <div v-if="loading" class="flex justify-center py-6 text-wa-muted">
        <Icon name="loader" class="animate-spin" />
      </div>
      <p v-else-if="!chats.length" class="px-6 py-10 text-center text-sm text-wa-muted">
        {{ search ? 'No chats match your search.' : 'No chats yet.' }}
      </p>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import AppSwitcher from './AppSwitcher.vue'
import Avatar from './Avatar.vue'
import Icon from './Icon.vue'
import Ticks from './Ticks.vue'
import { agentName, state } from '@/store'
import { UNASSIGNED, listTime, previewText } from '@/utils'

const props = defineProps({
  chats: { type: Array, default: () => [] },
  loading: Boolean,
  hasMore: Boolean,
  activeNumber: { type: String, default: null },
  search: { type: String, default: '' },
  agent: { type: String, default: '' },
})
const emit = defineEmits([
  'select-account',
  'open',
  'load-more',
  'new-chat',
  'update:search',
  'update:agent',
])

const scroller = ref(null)

function onScroll() {
  const el = scroller.value
  if (!el || props.loading || !props.hasMore) return
  if (el.scrollTop + el.clientHeight > el.scrollHeight - 200) emit('load-more')
}
</script>
