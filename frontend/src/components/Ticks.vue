<template>
  <span class="inline-flex shrink-0" :title="titles[state]">
    <Icon v-if="state === 'pending'" name="clock" :size="size - 2" class="text-wa-muted" />
    <Icon v-else-if="state === 'sent'" name="check" :size="size" class="text-wa-muted" />
    <Icon v-else-if="state === 'delivered'" name="checkCheck" :size="size" class="text-wa-muted" />
    <Icon v-else-if="state === 'read'" name="checkCheck" :size="size" class="text-wa-tick" />
    <Icon v-else name="alert" :size="size - 2" class="text-red-500" />
  </span>
</template>

<script setup>
import { computed } from 'vue'
import Icon from './Icon.vue'
import { tickState } from '@/utils'

const props = defineProps({
  message: { type: Object, required: true },
  size: { type: Number, default: 16 },
})

const state = computed(() => tickState(props.message))
const titles = {
  pending: 'Sending',
  sent: 'Sent',
  delivered: 'Delivered',
  read: 'Read',
  failed: 'Not delivered',
}
</script>
