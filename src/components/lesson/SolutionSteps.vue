<template>
  <ol class="sol">
    <li
      v-for="(s, i) in visible"
      :key="i"
      :class="['sol-step', { 'sol-step--current': i === current }]"
    >
      <span class="sol-num">{{ i + 1 }}</span>
      <div class="sol-body">
        <p class="sol-say">{{ s.say }}</p>
        <p v-if="s.value !== undefined" class="sol-calc">
          <template v-if="s.expr">{{ s.expr }} = </template>
          <template v-else-if="i === steps.length - 1">Answer: </template>
          <template v-else>→ </template>
          <strong>{{ fmt(s.value) }}</strong>
        </p>
      </div>
    </li>
  </ol>
</template>

<script setup>
import { computed } from 'vue'
import { fmt } from '@/lessons/solvers'

const props = defineProps({
  steps: { type: Array, required: true },
  upto: { type: Number, default: null },
  current: { type: Number, default: -1 },
})

const visible = computed(() => props.steps.slice(0, props.upto ?? props.steps.length))
</script>

<style scoped>
.sol {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  text-align: left;
}

.sol-step {
  display: flex;
  gap: 0.75rem;
  padding: 0.7rem 0.85rem;
  border-radius: 10px;
  background: var(--color-workshop);
  border: 1px solid var(--color-border-light);
  animation: slide 0.3s ease;
}

.sol-step--current {
  border-color: var(--color-plasma);
  box-shadow: 0 0 0 3px var(--color-plasma-soft);
}

.sol-num {
  flex-shrink: 0;
  width: 1.5rem;
  height: 1.5rem;
  border-radius: 50%;
  display: grid;
  place-items: center;
  background: var(--color-workshop-alt);
  color: var(--color-subtext);
  font-size: 0.72rem;
  font-weight: 700;
}

.sol-step--current .sol-num { background: var(--color-plasma); color: #fff; }

.sol-say { font-size: 0.9rem; color: var(--color-charcoal); line-height: 1.5; }

.sol-calc {
  margin-top: 0.25rem;
  font-family: var(--font-family-serif);
  font-size: 1.05rem;
  color: var(--color-subtext);
}

.sol-calc strong { color: var(--color-plasma-dim); }

@keyframes slide {
  from { opacity: 0; transform: translateY(6px); }
  to { opacity: 1; transform: translateY(0); }
}
</style>
