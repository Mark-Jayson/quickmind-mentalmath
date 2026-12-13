<template>
  <div :class="['problem', `problem--${size}`]" aria-live="polite">
    <span class="problem-expr">
      <span
        v-for="(tk, i) in tokens"
        :key="i"
        :class="['tk', { 'tk-sym': tk.sym, 'tk-hl': tk.id && hl.includes(tk.id) }]"
      >{{ tk.t }}</span>
    </span>
    <span v-if="showAnswer" class="problem-ans">
      <span class="tk tk-sym"> = </span>
      <span :class="['tk', 'tk-ans', { 'tk-ans--known': answer !== null }]">{{ answer === null ? '?' : fmt(answer) }}</span>
    </span>
  </div>
</template>

<script setup>
import { fmt } from '@/lessons/solvers'

defineProps({
  tokens: { type: Array, required: true },
  hl: { type: Array, default: () => [] },
  answer: { type: [Number, String], default: null },
  showAnswer: { type: Boolean, default: true },
  size: { type: String, default: 'lg' },
})
</script>

<style scoped>
.problem {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  align-items: baseline;
  gap: 0 0.1em;
  font-family: var(--font-family-serif);
  font-weight: 700;
  color: var(--color-charcoal);
  text-align: center;
  line-height: 1.25;
}

.problem--lg { font-size: clamp(1.7rem, 7vw, 2.6rem); }
.problem--md { font-size: clamp(1.3rem, 5vw, 1.8rem); }

.problem-expr, .problem-ans { white-space: pre; }

.tk {
  display: inline-block;
  border-radius: 6px;
  padding: 0 0.04em;
  transition: background 0.25s ease, color 0.25s ease, transform 0.25s ease;
}

.tk-sym { color: var(--color-subtext); font-weight: 400; }

.tk-hl {
  background: var(--color-plasma-soft);
  color: var(--color-plasma-dim);
  box-shadow: 0 0 0 2px var(--color-plasma);
  transform: translateY(-2px);
}

.tk-ans { color: var(--color-subtext); }
.tk-ans--known { color: var(--color-plasma-dim); }
</style>
