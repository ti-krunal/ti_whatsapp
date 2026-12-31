<template>
  <div class="relative">
    <button
      class="rounded-full p-2 text-wa-muted hover:bg-black/5"
      :class="open ? 'bg-black/5' : ''"
      title="Apps"
      @click.stop="toggle"
    >
      <Icon name="grid" />
    </button>
    <div
      v-if="open"
      class="absolute right-0 top-11 z-30 w-60 overflow-hidden rounded-lg bg-white py-2 shadow-lg"
      @click.stop
    >
      <div class="px-4 pb-1 text-xs font-medium uppercase tracking-wide text-wa-muted">Apps</div>
      <div v-if="loading" class="flex justify-center py-3 text-wa-muted">
        <Icon name="loader" class="animate-spin" />
      </div>
      <a
        v-for="app in apps"
        :key="app.name + app.route"
        :href="app.route"
        class="flex items-center gap-3 px-4 py-2 text-sm text-wa-text hover:bg-wa-panel"
      >
        <img v-if="app.logo" :src="app.logo" class="h-6 w-6 shrink-0 rounded object-contain" alt="" />
        <span v-else class="h-6 w-6 shrink-0 rounded bg-wa-panel" />
        <span class="truncate">{{ app.title }}</span>
      </a>
    </div>
  </div>
</template>

<script setup>
import { onBeforeUnmount, ref } from 'vue'
import { call } from 'frappe-ui'
import Icon from './Icon.vue'
import { errorText } from '@/api'
import { toast } from '@/store'

const open = ref(false)
const loading = ref(false)
const apps = ref([])
let loaded = false

// Desk is not in add_to_apps_screen; Frappe CRM adds it the same way.
const DESK = { name: 'frappe', title: 'Desk', route: '/desk', logo: '/assets/frappe/images/framework.png' }

async function load() {
  loading.value = true
  try {
    const list = await call('frappe.apps.get_apps')
    apps.value = [DESK, ...list.filter((app) => app.name !== 'ti_whatsapp' && app.route)]
    loaded = true
  } catch (e) {
    toast(errorText(e))
  } finally {
    loading.value = false
  }
}

function close() {
  open.value = false
}

function toggle() {
  open.value = !open.value
  if (open.value) {
    if (!loaded) load()
    setTimeout(() => window.addEventListener('click', close, { once: true }))
  }
}

onBeforeUnmount(() => window.removeEventListener('click', close))
</script>
