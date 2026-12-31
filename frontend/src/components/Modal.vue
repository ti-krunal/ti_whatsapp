<template>
  <Teleport to="body">
    <div
      v-if="modelValue"
      class="fixed inset-0 z-50 flex items-end justify-center bg-black/40 sm:items-center"
      @mousedown.self="close"
    >
      <div
        class="flex max-h-[90vh] w-full flex-col overflow-hidden rounded-t-xl bg-white shadow-xl sm:rounded-xl"
        :class="widthClass"
        role="dialog"
        aria-modal="true"
      >
        <div class="flex items-center gap-3 border-b border-wa-border px-5 py-4">
          <h2 class="flex-1 text-base font-semibold text-wa-text">{{ title }}</h2>
          <button class="rounded-full p-1 text-wa-muted hover:bg-wa-panel" @click="close">
            <Icon name="x" />
          </button>
        </div>
        <div class="flex-1 overflow-y-auto px-5 py-4">
          <slot />
        </div>
        <div v-if="$slots.actions" class="flex justify-end gap-2 border-t border-wa-border px-5 py-3">
          <slot name="actions" />
        </div>
      </div>
    </div>
  </Teleport>
</template>

<script setup>
import { computed, onBeforeUnmount, watch } from 'vue'
import Icon from './Icon.vue'

const props = defineProps({
  modelValue: Boolean,
  title: { type: String, default: '' },
  size: { type: String, default: 'md' },
})
const emit = defineEmits(['update:modelValue'])

const widthClass = computed(
  () => ({ sm: 'sm:max-w-sm', md: 'sm:max-w-lg', lg: 'sm:max-w-2xl' })[props.size] || 'sm:max-w-lg',
)

function close() {
  emit('update:modelValue', false)
}

function onKey(e) {
  if (e.key === 'Escape') close()
}

watch(
  () => props.modelValue,
  (open) => {
    if (open) window.addEventListener('keydown', onKey)
    else window.removeEventListener('keydown', onKey)
  },
)
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
</script>
