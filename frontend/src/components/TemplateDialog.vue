<template>
  <Modal :model-value="modelValue" :title="newChat ? 'New chat' : 'Send template'" size="lg" @update:model-value="$emit('update:modelValue', $event)">
    <div class="flex flex-col gap-4">
      <div v-if="newChat">
        <label class="mb-1 block text-sm font-medium">Phone number</label>
        <input
          v-model="phone"
          type="tel"
          placeholder="Country code and number, e.g. 919876543210"
          class="w-full rounded-md border-wa-border text-sm focus:border-wa-accent focus:ring-wa-accent"
        />
        <p class="mt-1 text-xs text-wa-muted">
          WhatsApp only lets a business start a chat with an approved template.
        </p>
      </div>

      <!-- template list -->
      <div v-if="!selected">
        <label class="mb-1 block text-sm font-medium">Template</label>
        <input
          v-model="query"
          type="search"
          placeholder="Search templates"
          class="mb-2 w-full rounded-md border-wa-border text-sm focus:border-wa-accent focus:ring-wa-accent"
        />
        <div v-if="loading" class="flex justify-center py-6 text-wa-muted">
          <Icon name="loader" class="animate-spin" />
        </div>
        <p v-else-if="!filtered.length" class="py-6 text-center text-sm text-wa-muted">
          No approved templates for this account.
        </p>
        <div v-else class="flex max-h-80 flex-col divide-y divide-wa-border overflow-y-auto rounded-md border border-wa-border">
          <button
            v-for="t in filtered"
            :key="t.name"
            class="px-3 py-2 text-left hover:bg-wa-panel disabled:cursor-not-allowed disabled:opacity-60"
            :disabled="Boolean(t.unsupported_reason)"
            :title="t.unsupported_reason || ''"
            @click="choose(t)"
          >
            <div class="flex items-center gap-2">
              <span class="flex-1 truncate text-sm font-medium">{{ t.template_name }}</span>
              <span class="shrink-0 text-[11px] uppercase text-wa-muted">{{ t.category }} · {{ t.language_code }}</span>
            </div>
            <div class="line-clamp-2 text-xs text-wa-muted">{{ t.template }}</div>
            <div v-if="t.unsupported_reason" class="text-xs text-red-600">{{ t.unsupported_reason }}</div>
            <div v-else-if="t.other_account" class="text-xs text-amber-700">
              Linked to {{ t.other_account }} in WhatsApp Templates. Meta rejects it if it is not in
              this account's business.
            </div>
          </button>
        </div>
      </div>

      <!-- chosen template -->
      <div v-else class="flex flex-col gap-3">
        <div class="flex items-center gap-2">
          <span class="flex-1 text-sm font-medium">{{ selected.template_name }}</span>
          <button class="text-sm text-wa-accent-dark hover:underline" @click="selected = null">Change</button>
        </div>

        <div v-if="selected.header_type === 'IMAGE' || selected.header_type === 'DOCUMENT'">
          <label class="mb-1 block text-sm font-medium">
            Header {{ selected.header_type === 'IMAGE' ? 'image' : 'document' }}
            <span v-if="selected.header_type === 'IMAGE' && selected.sample" class="font-normal text-wa-muted">(optional, the template sample is used otherwise)</span>
          </label>
          <input
            type="file"
            :accept="selected.header_type === 'IMAGE' ? 'image/jpeg,image/png' : '*/*'"
            class="block w-full text-sm"
            @change="headerFile = $event.target.files?.[0] || null"
          />
        </div>

        <div v-for="i in selected.param_count" :key="i">
          <label class="mb-1 block text-sm font-medium" v-text="placeholderLabel(i)" />
          <input
            v-model="params[i - 1]"
            type="text"
            class="w-full rounded-md border-wa-border text-sm focus:border-wa-accent focus:ring-wa-accent"
          />
        </div>

        <div class="wa-chat-bg rounded-md p-3">
          <div class="ml-auto max-w-[90%] rounded-lg rounded-tr-none bg-wa-out px-3 py-2 text-sm shadow-sm">
            <div v-if="selected.header && selected.header_type === 'TEXT'" class="mb-1 font-semibold">{{ selected.header }}</div>
            <div class="wa-text whitespace-pre-wrap break-words" v-html="formatText(rendered)" />
            <div v-if="selected.footer" class="mt-1 text-xs text-wa-muted">{{ selected.footer }}</div>
          </div>
        </div>
      </div>
    </div>

    <template #actions>
      <button class="rounded-md px-4 py-2 text-sm text-wa-muted hover:bg-wa-panel" @click="$emit('update:modelValue', false)">
        Cancel
      </button>
      <button
        class="rounded-md bg-wa-accent px-4 py-2 text-sm font-medium text-white hover:bg-wa-accent-dark disabled:opacity-50"
        :disabled="!canSend || sending"
        @click="send"
      >
        {{ sending ? 'Sending…' : 'Send' }}
      </button>
    </template>
  </Modal>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import Icon from './Icon.vue'
import Modal from './Modal.vue'
import { api, errorText, uploadFile } from '@/api'
import { toast } from '@/store'
import { formatText } from '@/utils'

const props = defineProps({
  modelValue: Boolean,
  account: { type: String, required: true },
  number: { type: String, default: '' },
  newChat: Boolean,
})
const emit = defineEmits(['update:modelValue', 'sent'])

const templates = ref([])
const loading = ref(false)
const query = ref('')
const selected = ref(null)
const params = ref([])
const headerFile = ref(null)
const phone = ref('')
const sending = ref(false)
let loadedFor = null

const filtered = computed(() => {
  const q = query.value.trim().toLowerCase()
  if (!q) return templates.value
  return templates.value.filter(
    (t) => t.template_name?.toLowerCase().includes(q) || t.template?.toLowerCase().includes(q),
  )
})

const rendered = computed(() => {
  let body = selected.value?.template || ''
  for (let i = 1; i <= (selected.value?.param_count || 0); i++) {
    const value = params.value[i - 1]
    body = body.replace(new RegExp(`\\{\\{\\s*${i}\\s*\\}\\}`, 'g'), value ? value : `{{${i}}}`)
  }
  return body
})

const targetNumber = computed(() => (props.newChat ? phone.value : props.number).replace(/[+\s-]/g, ''))

const canSend = computed(() => {
  const t = selected.value
  if (!t || !/^\d{6,15}$/.test(targetNumber.value)) return false
  for (let i = 0; i < t.param_count; i++) if (!params.value[i]?.trim()) return false
  if (t.header_type === 'DOCUMENT' && !headerFile.value) return false
  if (t.header_type === 'IMAGE' && !headerFile.value && !t.sample) return false
  return true
})

function placeholderLabel(i) {
  return 'Value {' + '{' + i + '}' + '}'
}

function choose(t) {
  selected.value = t
  params.value = Array.from({ length: t.param_count }, () => '')
  headerFile.value = null
}

async function load() {
  if (loadedFor === props.account) return
  loading.value = true
  try {
    templates.value = await api.getTemplates(props.account)
    loadedFor = props.account
  } catch (e) {
    toast(errorText(e))
  } finally {
    loading.value = false
  }
}

watch(
  () => props.modelValue,
  (open) => {
    if (!open) return
    selected.value = null
    query.value = ''
    phone.value = ''
    load()
  },
)
watch(
  () => props.account,
  () => (loadedFor = null),
)

async function send() {
  if (!canSend.value) return
  sending.value = true
  try {
    const attach = headerFile.value ? await uploadFile(headerFile.value) : undefined
    const message = await api.sendTemplate({
      account: props.account,
      number: targetNumber.value,
      template: selected.value.name,
      params: params.value.slice(0, selected.value.param_count).map((p) => p.trim()),
      attach,
    })
    emit('sent', { ...message, number: targetNumber.value })
  } catch (e) {
    toast(errorText(e))
  } finally {
    sending.value = false
  }
}
</script>
