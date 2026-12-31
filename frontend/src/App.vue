<template>
  <div class="h-full bg-wa-panel text-wa-text">
    <RouterView />
    <div class="pointer-events-none fixed bottom-4 left-1/2 z-[60] flex w-full max-w-md -translate-x-1/2 flex-col gap-2 px-4">
      <div
        v-for="t in state.toasts"
        :key="t.id"
        class="pointer-events-auto whitespace-pre-line rounded-lg px-4 py-3 text-sm shadow-lg"
        :class="t.kind === 'error' ? 'bg-red-600 text-white' : 'bg-gray-800 text-white'"
      >
        {{ t.text }}
      </div>
    </div>
  </div>
</template>

<script setup>
import { state } from './store'
</script>
