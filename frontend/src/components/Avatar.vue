<template>
  <div
    class="flex shrink-0 select-none items-center justify-center rounded-full font-medium text-white"
    :style="{
      width: size + 'px',
      height: size + 'px',
      fontSize: Math.round(size * 0.38) + 'px',
      background: color,
    }"
  >
    <Icon v-if="isNumber" name="user" :size="Math.round(size * 0.55)" />
    <template v-else>{{ letters }}</template>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import Icon from './Icon.vue'
import { avatarColor, initials } from '@/utils'

const props = defineProps({
  name: { type: String, default: '' },
  colorKey: { type: String, default: '' },
  size: { type: Number, default: 40 },
})

const isNumber = computed(() => !props.name || props.name.startsWith('+'))
const letters = computed(() => initials(props.name))
const color = computed(() =>
  isNumber.value ? '#dfe5e7' : avatarColor(props.colorKey || props.name),
)
</script>
