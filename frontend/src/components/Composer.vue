<template>
  <div class="shrink-0 bg-wa-panel">
    <!-- reply preview -->
    <div v-if="replyTo" class="flex items-center gap-2 px-4 pt-2">
      <div
        class="min-w-0 flex-1 rounded-md border-l-4 bg-white/70 px-3 py-1.5"
        :class="replyTo.type === 'Outgoing' ? 'border-wa-accent' : 'border-[#6b7fd7]'"
      >
        <div class="text-xs font-medium" :class="replyTo.type === 'Outgoing' ? 'text-wa-accent-dark' : 'text-[#5b6bc7]'">
          {{ replyTo.type === 'Outgoing' ? 'You' : replyTo.profile_name || 'Customer' }}
        </div>
        <div class="truncate text-xs text-wa-muted">{{ previewText(replyTo) }}</div>
      </div>
      <button class="rounded-full p-1 text-wa-muted hover:bg-black/5" @click="$emit('cancel-reply')">
        <Icon name="x" :size="18" />
      </button>
    </div>

    <!-- file waiting for a caption -->
    <div v-if="pending" class="flex items-center gap-3 px-4 pt-2">
      <img v-if="pending.kind === 'image'" :src="pending.preview" class="h-16 w-16 rounded object-cover" />
      <div v-else class="flex h-16 w-16 items-center justify-center rounded bg-white text-wa-muted">
        <Icon :name="pending.kind === 'video' ? 'play' : 'file'" :size="24" />
      </div>
      <div class="min-w-0 flex-1">
        <div class="truncate text-sm">{{ pending.file.name }}</div>
        <div class="text-xs text-wa-muted">
          {{ pending.kind }} · {{ (pending.file.size / 1024 / 1024).toFixed(2) }} MB
          <template v-if="pending.kind !== 'audio'"> · type a caption below</template>
        </div>
      </div>
      <button class="rounded-full p-1 text-wa-muted hover:bg-black/5" title="Remove" @click="clearPending">
        <Icon name="x" :size="18" />
      </button>
    </div>

    <EmojiPicker v-if="emojiOpen" class="mx-2 mt-2 rounded-lg shadow" @select="insertEmoji" />

    <!-- recording bar -->
    <div v-if="recording" class="flex items-center gap-3 px-4 py-3">
      <button class="rounded-full p-2 text-red-500 hover:bg-black/5" title="Cancel" @click="stopRecording(false)">
        <Icon name="trash" />
      </button>
      <span class="h-2.5 w-2.5 animate-pulse rounded-full bg-red-500" />
      <span class="flex-1 font-mono text-sm text-wa-text">{{ recordingTime }}</span>
      <button
        class="rounded-full bg-wa-accent p-3 text-white hover:bg-wa-accent-dark"
        title="Send voice message"
        @click="stopRecording(true)"
      >
        <Icon name="send" :size="18" />
      </button>
    </div>

    <!-- input row -->
    <div v-else class="flex items-end gap-1 px-2 py-2 sm:px-4">
      <button
        class="rounded-full p-2 hover:bg-black/5"
        :class="emojiOpen ? 'text-wa-accent' : 'text-wa-muted'"
        title="Emoji"
        @click="emojiOpen = !emojiOpen"
      >
        <Icon name="smile" :size="24" />
      </button>
      <div class="relative">
        <button class="rounded-full p-2 text-wa-muted hover:bg-black/5" title="Attach" @click.stop="attachOpen = !attachOpen">
          <Icon name="paperclip" :size="22" />
        </button>
        <div
          v-if="attachOpen"
          class="absolute bottom-12 left-0 z-20 w-56 overflow-hidden rounded-lg bg-white py-2 shadow-lg"
        >
          <button class="flex w-full items-center gap-3 px-4 py-2 text-sm hover:bg-wa-panel" @click="pick('document')">
            <Icon name="file" class="text-[#7f66ff]" /> Document
          </button>
          <button class="flex w-full items-center gap-3 px-4 py-2 text-sm hover:bg-wa-panel" @click="pick('media')">
            <Icon name="image" class="text-[#007bfc]" /> Photos &amp; videos
          </button>
          <button class="flex w-full items-center gap-3 px-4 py-2 text-sm hover:bg-wa-panel" @click="pick('audio')">
            <Icon name="mic" class="text-[#ff2e74]" /> Audio file
          </button>
          <button class="flex w-full items-center gap-3 px-4 py-2 text-sm hover:bg-wa-panel" @click="templateClicked">
            <Icon name="template" class="text-wa-accent" /> Template
          </button>
        </div>
      </div>
      <input ref="fileInput" type="file" class="hidden" :accept="accept" @change="onFile" />

      <textarea
        ref="input"
        v-model="text"
        rows="1"
        :disabled="disabled"
        :placeholder="pending ? 'Add a caption' : 'Type a message'"
        class="max-h-32 min-h-[42px] flex-1 resize-none rounded-lg border-0 bg-white px-3 py-[10px] text-[15px] leading-5 placeholder:text-wa-muted focus:ring-0"
        @input="autosize"
        @keydown.enter.exact.prevent="submit"
      />

      <button
        v-if="text.trim() || pending"
        class="rounded-full p-2 text-wa-muted hover:bg-black/5"
        title="Send"
        :disabled="disabled"
        @click="submit"
      >
        <Icon name="send" :size="24" />
      </button>
      <button
        v-else
        class="rounded-full p-2 text-wa-muted hover:bg-black/5"
        title="Record voice message"
        :disabled="disabled"
        @click="startRecording"
      >
        <Icon name="mic" :size="24" />
      </button>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import Recorder from 'opus-recorder'
import encoderPath from 'opus-recorder/dist/encoderWorker.min.js?url'
import EmojiPicker from './EmojiPicker.vue'
import Icon from './Icon.vue'
import { toast } from '@/store'
import { mediaKind, previewText } from '@/utils'

const props = defineProps({
  replyTo: { type: Object, default: null },
  disabled: Boolean,
})
const emit = defineEmits(['send-text', 'send-file', 'send-template', 'cancel-reply'])

const text = ref('')
const input = ref(null)
const fileInput = ref(null)
const emojiOpen = ref(false)
const attachOpen = ref(false)
const pickKind = ref('document')
const pending = ref(null)

const accept = computed(
  () =>
    ({
      document: '*/*',
      media: 'image/jpeg,image/png,video/mp4,video/3gpp',
      audio: 'audio/aac,audio/mp4,audio/mpeg,audio/amr,audio/ogg',
    })[pickKind.value],
)

function autosize() {
  const el = input.value
  if (!el) return
  el.style.height = 'auto'
  el.style.height = Math.min(el.scrollHeight, 128) + 'px'
}

function insertEmoji(emoji) {
  const el = input.value
  const start = el?.selectionStart ?? text.value.length
  const end = el?.selectionEnd ?? text.value.length
  text.value = text.value.slice(0, start) + emoji + text.value.slice(end)
  nextTick(() => {
    el?.focus()
    el?.setSelectionRange(start + emoji.length, start + emoji.length)
  })
}

function pick(kind) {
  attachOpen.value = false
  pickKind.value = kind
  nextTick(() => fileInput.value.click())
}

function templateClicked() {
  attachOpen.value = false
  emit('send-template')
}

function onFile(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file) return
  let { kind, error } = mediaKind(file)
  if (error) return toast(error)
  // "Document" sends any file as a document, like WhatsApp Web does
  if (pickKind.value === 'document') kind = 'document'
  clearPending()
  pending.value = { file, kind, preview: kind === 'image' ? URL.createObjectURL(file) : null }
  input.value?.focus()
}

function clearPending() {
  if (pending.value?.preview) URL.revokeObjectURL(pending.value.preview)
  pending.value = null
}

function submit() {
  if (props.disabled) return
  const value = text.value.trim()
  if (pending.value) {
    emit('send-file', {
      file: pending.value.file,
      kind: pending.value.kind,
      caption: pending.value.kind === 'audio' ? '' : value,
    })
    clearPending()
  } else if (value) {
    emit('send-text', value)
  } else {
    return
  }
  text.value = ''
  emojiOpen.value = false
  nextTick(autosize)
}

// ---- voice messages ----------------------------------------------------
// Browsers record WebM (Chrome) or MP4 (Safari), which Meta does not accept for
// audio. opus-recorder encodes OGG/Opus in the browser instead.

const recording = ref(false)
const seconds = ref(0)
let recorder = null
let timer = null
let keep = false

const recordingTime = computed(() => {
  const m = Math.floor(seconds.value / 60)
  const s = String(seconds.value % 60).padStart(2, '0')
  return `${m}:${s}`
})

async function startRecording() {
  if (!Recorder.isRecordingSupported()) {
    return toast('This browser cannot record audio.')
  }
  recorder = new Recorder({
    encoderPath,
    numberOfChannels: 1,
    encoderApplication: 2048, // voice
    encoderSampleRate: 48000,
  })
  recorder.ondataavailable = (data) => {
    if (!keep) return
    const blob = new Blob([data], { type: 'audio/ogg' })
    const file = new File([blob], `voice-${Date.now()}.ogg`, { type: 'audio/ogg' })
    if (file.size > 16 * 1024 * 1024) return toast('Voice messages can be at most 16 MB')
    emit('send-file', { file, kind: 'audio', caption: '' })
  }
  try {
    await recorder.start()
  } catch (e) {
    recorder = null
    return toast('Microphone not available: ' + (e?.message || e))
  }
  keep = false
  seconds.value = 0
  recording.value = true
  timer = setInterval(() => seconds.value++, 1000)
}

function stopRecording(send) {
  keep = send && seconds.value > 0
  clearInterval(timer)
  recording.value = false
  recorder?.stop()
  recorder = null
}

function closeAttach() {
  attachOpen.value = false
}
watch(attachOpen, (open) => {
  if (open) setTimeout(() => window.addEventListener('click', closeAttach, { once: true }))
})

onBeforeUnmount(() => {
  clearPending()
  if (recording.value) stopRecording(false)
  window.removeEventListener('click', closeAttach)
})
</script>
