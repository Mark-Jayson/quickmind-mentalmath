<template>
  <div :class="['head', { 'head--empty': !text }]" aria-live="polite">
    <Brain :size="16" class="head-icon" aria-hidden="true" />
    <span class="head-label">In your head:</span>
    <strong :key="text" class="head-value">{{ text || '…' }}</strong>
  </div>
</template>

<script setup>
import { Brain } from 'lucide-vue-next'

defineProps({ text: { type: String, default: '' } })
</script>

<style scoped>
.head {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  padding: 0.45rem 0.9rem;
  border-radius: 999px;
  background: var(--color-void);
  color: #fff;
  font-size: 0.85rem;
  max-width: 100%;
}

.head--empty { opacity: 0.55; }
.head-icon { color: var(--color-plasma-glow); flex-shrink: 0; }
.head-label { color: rgba(255, 255, 255, 0.7); white-space: nowrap; }

.head-value {
  font-family: var(--font-family-serif);
  font-size: 1rem;
  animation: pop 0.3s ease;
  overflow-wrap: anywhere;
}

@keyframes pop {
  from { transform: scale(0.85); opacity: 0.4; }
  to { transform: scale(1); opacity: 1; }
}
</style>
