<template>
  <div class="flex h-64 flex-col bg-white">
    <div class="flex gap-1 border-b border-wa-border px-3 pt-2">
      <button
        v-for="(group, i) in EMOJI_GROUPS"
        :key="group.name"
        class="border-b-2 px-2 pb-1.5 text-sm"
        :class="i === active ? 'border-wa-accent text-wa-accent-dark' : 'border-transparent text-wa-muted'"
        @click="active = i"
      >
        {{ group.name }}
      </button>
    </div>
    <div class="wa-scroll grid flex-1 grid-cols-8 content-start gap-1 overflow-y-auto p-2 sm:grid-cols-12">
      <button
        v-for="emoji in EMOJI_GROUPS[active].emojis"
        :key="emoji"
        class="rounded p-1 text-2xl leading-none hover:bg-wa-panel"
        @click="$emit('select', emoji)"
      >
        {{ emoji }}
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { EMOJI_GROUPS } from '@/emojis'

defineEmits(['select'])
const active = ref(0)
</script>
