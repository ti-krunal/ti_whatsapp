<template>
  <div
    class="group flex px-[2%]"
    :class="[outgoing ? 'justify-end' : 'justify-start', firstOfGroup ? 'mt-3' : 'mt-0.5', reactions.length ? 'mb-4' : '']"
  >
    <div
      class="relative max-w-[85%] rounded-lg px-2 pb-1.5 pt-1.5 text-[14.2px] leading-[19px] shadow-sm transition-colors sm:max-w-[65%]"
      :class="[
        outgoing ? 'bg-wa-out' : 'bg-white',
        firstOfGroup ? (outgoing ? 'rounded-tr-none' : 'rounded-tl-none') : '',
        highlight ? 'ring-2 ring-wa-accent' : '',
      ]"
    >
      <!-- menu -->
      <div
        v-if="canAct && message.message_id"
        class="absolute top-1 z-10 hidden group-hover:block"
        :class="outgoing ? '-left-[74px]' : '-right-[74px]'"
      >
        <div class="flex gap-1">
          <button class="rounded-full bg-white/90 p-1.5 text-wa-muted shadow hover:text-wa-text" title="React" @click.stop="pickerOpen = !pickerOpen">
            <Icon name="smile" :size="16" />
          </button>
          <button class="rounded-full bg-white/90 p-1.5 text-wa-muted shadow hover:text-wa-text" title="Reply" @click.stop="$emit('reply')">
            <Icon name="reply" :size="16" />
          </button>
        </div>
      </div>
      <div
        v-if="pickerOpen"
        class="absolute -top-11 z-20 flex gap-1 rounded-full bg-white px-2 py-1 shadow-lg"
        :class="outgoing ? 'right-0' : 'left-0'"
      >
        <button
          v-for="emoji in QUICK_REACTIONS"
          :key="emoji"
          class="rounded-full p-1 text-xl leading-none hover:bg-wa-panel"
          @click="pick(emoji)"
        >
          {{ emoji }}
        </button>
      </div>

      <!-- template label -->
      <div v-if="message.message_type === 'Template'" class="mb-1 flex items-center gap-1 text-[11px] text-wa-muted">
        <Icon name="template" :size="12" /> Template{{ message.template ? ': ' + message.template : '' }}
      </div>

      <!-- quoted message -->
      <button
        v-if="message.is_reply && message.reply_to_message_id"
        class="mb-1 block w-full overflow-hidden rounded-md border-l-4 bg-black/5 px-2 py-1 text-left"
        :class="message.quoted?.type === 'Outgoing' ? 'border-wa-accent' : 'border-[#6b7fd7]'"
        @click="$emit('jump', message.reply_to_message_id)"
      >
        <div class="text-xs font-medium" :class="message.quoted?.type === 'Outgoing' ? 'text-wa-accent-dark' : 'text-[#5b6bc7]'">
          {{ message.quoted ? (message.quoted.type === 'Outgoing' ? 'You' : quotedName) : 'Message' }}
        </div>
        <div class="line-clamp-2 text-xs text-wa-muted">
          {{ message.quoted ? previewText(message.quoted) : 'Original message not loaded' }}
        </div>
      </button>

      <!-- media -->
      <div v-if="message.content_type === 'image' && message.attach" class="mb-1">
        <a :href="message.attach" target="_blank" rel="noopener">
          <img :src="message.attach" class="max-h-80 w-full min-w-[200px] rounded-md object-cover" loading="lazy" />
        </a>
      </div>
      <video
        v-else-if="message.content_type === 'video' && message.attach"
        :src="message.attach"
        controls
        preload="metadata"
        class="mb-1 max-h-80 w-full rounded-md bg-black"
      />
      <audio
        v-else-if="message.content_type === 'audio' && message.attach"
        :src="message.attach"
        controls
        preload="metadata"
        class="mb-1 w-64 max-w-full"
      />
      <a
        v-else-if="message.content_type === 'document' && message.attach"
        :href="message.attach"
        target="_blank"
        rel="noopener"
        class="mb-1 flex items-center gap-3 rounded-md bg-black/5 px-3 py-2"
      >
        <Icon name="file" :size="28" class="shrink-0 text-wa-muted" />
        <span class="min-w-0 flex-1 truncate text-sm">{{ fileName(message.attach) }}</span>
        <Icon name="download" :size="18" class="shrink-0 text-wa-muted" />
      </a>
      <div
        v-else-if="isMedia && !message.attach"
        class="mb-1 flex items-center gap-2 rounded-md bg-black/5 px-3 py-2 text-sm text-wa-muted"
      >
        <Icon name="file" :size="18" /> {{ previewText({ content_type: message.content_type }) }} not available
      </div>

      <!-- other incoming kinds -->
      <div v-if="specialLabel" class="mb-0.5 text-[11px] uppercase tracking-wide text-wa-muted">{{ specialLabel }}</div>

      <!-- text, with room for the time on the last line -->
      <div class="wa-text whitespace-pre-wrap break-words text-wa-text">
        <span v-if="text" v-html="formatText(text)" />
        <span v-else-if="message.message_type === 'Template'" class="italic text-wa-muted">Template message</span>
        <span class="inline-block" :class="outgoing ? 'w-[70px]' : 'w-[46px]'" />
      </div>

      <!-- time and ticks -->
      <div class="absolute bottom-1 right-2 flex items-center gap-1 text-[11px] text-wa-muted">
        <Icon v-if="message.uploading" name="loader" :size="12" class="animate-spin" />
        <span>{{ timeOf(message.creation) }}</span>
        <Ticks v-if="outgoing" :message="message" />
      </div>

      <div v-if="message.error" class="mt-1 text-xs text-red-600">{{ message.error }}</div>
      <div v-if="outgoing && message.sender_name && firstOfGroup" class="mt-0.5 text-right text-[10px] text-wa-muted">
        {{ message.sender_name }}
      </div>

      <!-- reactions -->
      <div
        v-if="reactions.length"
        class="absolute -bottom-4 flex items-center gap-0.5 rounded-full bg-white px-1.5 py-0.5 text-sm shadow"
        :class="outgoing ? 'right-2' : 'left-2'"
        :title="reactionTitle"
      >
        <span v-for="(r, i) in reactions" :key="i">{{ r.emoji }}</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import Icon from './Icon.vue'
import Ticks from './Ticks.vue'
import { QUICK_REACTIONS } from '@/emojis'
import { fileName, formatText, previewText, timeOf } from '@/utils'

const props = defineProps({
  message: { type: Object, required: true },
  firstOfGroup: Boolean,
  highlight: Boolean,
  canAct: Boolean,
})
const emit = defineEmits(['reply', 'react', 'jump'])

const pickerOpen = ref(false)
const outgoing = computed(() => props.message.type === 'Outgoing')
const isMedia = computed(() => ['image', 'video', 'audio', 'document'].includes(props.message.content_type))
const reactions = computed(() => props.message.reactions || [])
const quotedName = computed(() => props.message.quoted?.profile_name || 'Customer')

const text = computed(() => {
  const m = props.message
  if (!m.message) return ''
  // incoming text may carry markup from the HTML Editor field; show it as text
  return m.message_type === 'Template' || m.type === 'Outgoing'
    ? m.message.replace(/<br\s*\/?>/gi, '\n').replace(/<[^>]*>/g, '')
    : m.message
})

const specialLabel = computed(() => {
  const labels = {
    button: 'Button reply',
    interactive: 'Interactive',
    flow: 'Form response',
    order: 'Order',
    location: 'Location',
    contact: 'Contact',
  }
  return labels[props.message.content_type] || ''
})

const reactionTitle = computed(() =>
  reactions.value.map((r) => `${r.from_me ? 'You' : 'Customer'}: ${r.emoji}`).join('\n'),
)

function pick(emoji) {
  pickerOpen.value = false
  emit('react', emoji)
}

function closePicker() {
  pickerOpen.value = false
}
watch(pickerOpen, (open) => {
  if (open) setTimeout(() => window.addEventListener('click', closePicker, { once: true }))
})
onBeforeUnmount(() => window.removeEventListener('click', closePicker))
</script>
