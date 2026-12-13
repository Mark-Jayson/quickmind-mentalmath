<template>
  <div :class="['ai', `ai--${state}`]">
    <div v-if="kind === 'day'" class="ai-days" role="group" :aria-label="label">
      <button
        v-for="d in DAYS"
        :key="d"
        type="button"
        class="ai-day"
        :disabled="disabled"
        @click="pickDay(d)"
      >{{ d.slice(0, 3) }}</button>
    </div>

    <template v-else>
      <form class="ai-row" @submit.prevent="submit">
        <input
          ref="field"
          :value="modelValue"
          type="text"
          class="ai-field"
          autocomplete="off"
          :inputmode="touch ? 'none' : 'numeric'"
          :readonly="touch"
          :disabled="disabled"
          :placeholder="placeholder"
          :aria-label="label"
          @input="onInput"
        />
        <button type="submit" class="ai-go" :disabled="disabled || !modelValue">Check</button>
      </form>

      <div v-if="touch" class="ai-pad" aria-hidden="true">
        <button
          v-for="k in keys"
          :key="k"
          type="button"
          :class="['ai-key', { 'ai-key--blank': !k }]"
          :disabled="disabled || !k"
          @click="press(k)"
        >{{ k === 'back' ? '⌫' : k }}</button>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick } from 'vue'
import { DAYS } from '@/lessons/solvers'

const props = defineProps({
  modelValue: { type: String, default: '' },
  kind: { type: String, default: 'number' }, // number | digits | day
  allowNegative: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
  state: { type: String, default: 'idle' }, // idle | right | wrong
  placeholder: { type: String, default: '?' },
  label: { type: String, default: 'Your answer' },
  autofocus: { type: Boolean, default: true },
})
const emit = defineEmits(['update:modelValue', 'submit'])

const field = ref(null)
// Phones and tablets get an on-screen number pad instead of the system keyboard,
// which keeps the problem in view.
const touch = typeof window !== 'undefined' && window.matchMedia?.('(pointer: coarse)').matches

const keys = computed(() => ['1', '2', '3', '4', '5', '6', '7', '8', '9', props.allowNegative ? '−' : '', '0', 'back'])

function clean(v) {
  let s = v.replace(/[^\d−-]/g, '').replace(/-/g, '−')
  if (!props.allowNegative) s = s.replace(/−/g, '')
  else s = s.replace(/(?!^)−/g, '')
  return s.slice(0, 9)
}

function onInput(e) {
  const v = clean(e.target.value)
  e.target.value = v
  emit('update:modelValue', v)
}

function press(k) {
  if (k === 'back') emit('update:modelValue', props.modelValue.slice(0, -1))
  else emit('update:modelValue', clean(props.modelValue + k))
}

function submit() {
  if (props.disabled || !props.modelValue) return
  emit('submit', props.modelValue.replace('−', '-'))
}

function pickDay(d) {
  emit('update:modelValue', d)
  emit('submit', d)
}

function focus() {
  if (!touch) nextTick(() => field.value?.focus())
}

onMounted(() => { if (props.autofocus) focus() })
defineExpose({ focus })
</script>

<style scoped>
.ai { width: 100%; max-width: 360px; }

.ai-row { display: flex; gap: 0.5rem; }

.ai-field {
  flex: 1;
  min-width: 0;
  padding: 0.7rem 0.9rem;
  border: 2px solid var(--color-border-light);
  border-radius: 10px;
  font-family: var(--font-family-serif);
  font-size: 1.4rem;
  font-weight: 700;
  text-align: center;
  color: var(--color-charcoal);
  background: var(--color-workshop);
  transition: border-color 0.2s, background 0.2s;
}

.ai-field:focus { outline: none; border-color: var(--color-plasma); }

.ai--right .ai-field { border-color: var(--color-success); background: #ecfdf5; }
.ai--wrong .ai-field { border-color: var(--color-error); background: #fef2f2; animation: shake 0.35s; }

.ai-go {
  padding: 0 1.1rem;
  border: none;
  border-radius: 10px;
  background: var(--color-plasma);
  color: #fff;
  font-weight: 700;
  font-size: 0.8rem;
  letter-spacing: 0.05em;
  text-transform: uppercase;
  cursor: pointer;
}

.ai-go:disabled { opacity: 0.45; cursor: default; }

.ai-pad {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 0.4rem;
  margin-top: 0.6rem;
}

.ai-key, .ai-day {
  padding: 0.75rem 0;
  border: 1px solid var(--color-border-light);
  border-radius: 10px;
  background: var(--color-workshop);
  font-size: 1.15rem;
  font-weight: 600;
  color: var(--color-charcoal);
  cursor: pointer;
  touch-action: manipulation;
}

.ai-key:active, .ai-day:active { background: var(--color-plasma-soft); }
.ai-key--blank { visibility: hidden; }

.ai-days {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 0.4rem;
}

.ai-day { font-size: 0.9rem; }
.ai-day:hover:not(:disabled) { border-color: var(--color-plasma); }
.ai--wrong .ai-days { animation: shake 0.35s; }

@keyframes shake {
  0%, 100% { transform: translateX(0); }
  25% { transform: translateX(-5px); }
  75% { transform: translateX(5px); }
}
</style>
