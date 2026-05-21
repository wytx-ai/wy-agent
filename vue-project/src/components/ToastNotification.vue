<template>
  <Teleport to="body">
    <div v-if="toasts.length > 0" class="toast-container">
      <div
        v-for="toast in toasts"
        :key="toast.id"
        class="toast"
        :class="`toast-${toast.type}`"
      >
        <span class="toast-icon">{{ iconMap[toast.type] }}</span>
        <span class="toast-message">{{ toast.message }}</span>
        <button class="toast-close" @click="remove(toast.id)">&times;</button>
      </div>
    </div>
  </Teleport>
</template>

<script setup>
import { ref } from 'vue'

const iconMap = {
  success: '✅',
  error: '❌',
  warning: '⚠️',
  info: 'ℹ️'
}

const toasts = ref([])
let nextId = 0

const add = (message, type = 'info', duration = 3000) => {
  const id = nextId++
  toasts.value.push({ id, message, type })
  if (duration > 0) {
    setTimeout(() => remove(id), duration)
  }
  return id
}

const remove = (id) => {
  const idx = toasts.value.findIndex(t => t.id === id)
  if (idx !== -1) toasts.value.splice(idx, 1)
}

const success = (msg, dur) => add(msg, 'success', dur)
const error = (msg, dur) => add(msg, 'error', dur)
const warning = (msg, dur) => add(msg, 'warning', dur)
const info = (msg, dur) => add(msg, 'info', dur)

defineExpose({ add, remove, success, error, warning, info })
</script>
