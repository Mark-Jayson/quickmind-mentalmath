<template>
  <div class="area">
    <div class="area-grid" :style="gridStyle">
      <span class="area-corner">×</span>
      <span v-for="c in cols" :key="`c${c}`" class="area-label area-label--top">{{ fmt(c) }}</span>
      <template v-for="r in rows" :key="`r${r}`">
        <span class="area-label area-label--side">{{ fmt(r) }}</span>
        <button
          v-for="c in cols"
          :key="`${r}-${c}`"
          type="button"
          :class="['area-cell', { 'area-cell--open': open.has(`${r}-${c}`) }]"
          :aria-label="`${c} times ${r}`"
          @click="toggle(r, c)"
        >
          <span class="area-q">{{ fmt(c) }} × {{ fmt(r) }}</span>
          <strong v-if="open.has(`${r}-${c}`)" class="area-v">{{ fmt(r * c) }}</strong>
        </button>
      </template>
    </div>

    <p class="area-sum">
      <template v-if="allOpen">
        {{ products.map(fmt).join(' + ') }} = <strong>{{ fmt(a * b) }}</strong>
      </template>
      <span v-else class="area-hint">Tap each box to multiply it.</span>
    </p>
    <button v-if="!allOpen" type="button" class="area-all" @click="openAll">Show all</button>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { fmt } from '@/lessons/solvers'

const props = defineProps({
  a: { type: Number, required: true },
  b: { type: Number, required: true },
})
const emit = defineEmits(['done'])

/** 632 → [600, 30, 2] (zero parts are left out). */
function parts(n) {
  const s = String(n)
  return [...s].map((d, i) => Number(d) * 10 ** (s.length - 1 - i)).filter(Boolean)
}

const cols = parts(props.a)
const rows = parts(props.b)
const products = computed(() => rows.flatMap((r) => cols.map((c) => r * c)))
const open = ref(new Set())
const allOpen = computed(() => open.value.size === rows.length * cols.length)

// Box sizes roughly follow the numbers, so the big part looks big.
const weight = (part, whole) => Math.max(part / whole, 0.3).toFixed(3)
const gridStyle = computed(() => ({
  gridTemplateColumns: `2.6rem ${cols.map((c) => `${weight(c, props.a)}fr`).join(' ')}`,
  gridTemplateRows: `auto ${rows.map((r) => `minmax(3.4rem, ${weight(r, props.b) * 7}rem)`).join(' ')}`,
}))

function toggle(r, c) {
  const next = new Set(open.value)
  next.add(`${r}-${c}`)
  open.value = next
  if (allOpen.value) emit('done')
}

function openAll() {
  open.value = new Set(rows.flatMap((r) => cols.map((c) => `${r}-${c}`)))
  emit('done')
}
</script>

<style scoped>
.area { display: flex; flex-direction: column; align-items: center; gap: 0.75rem; }

.area-grid {
  display: grid;
  gap: 4px;
  width: 100%;
  max-width: 520px;
}

.area-corner, .area-label {
  display: grid;
  place-items: center;
  font-family: var(--font-family-serif);
  font-weight: 700;
  color: var(--color-subtext);
  font-size: 0.95rem;
}

.area-label--top { padding-bottom: 0.25rem; }

.area-cell {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.15rem;
  padding: 0.3rem;
  min-width: 0;
  border: 2px dashed var(--color-plasma);
  border-radius: 8px;
  background: var(--color-workshop);
  cursor: pointer;
  transition: background 0.25s, border-color 0.25s;
}

.area-cell:hover { background: var(--color-plasma-soft); }

.area-cell--open {
  border-style: solid;
  background: var(--color-plasma-soft);
  cursor: default;
}

.area-q { font-size: 0.72rem; color: var(--color-subtext); overflow-wrap: anywhere; text-align: center; }

.area-v {
  font-family: var(--font-family-serif);
  font-size: 1.15rem;
  color: var(--color-plasma-dim);
  animation: pop 0.3s ease;
}

.area-sum {
  font-family: var(--font-family-serif);
  font-size: 1.15rem;
  color: var(--color-charcoal);
  text-align: center;
}

.area-sum strong { color: var(--color-plasma-dim); }

.area-hint { font-family: var(--font-family-sans); font-size: 0.85rem; color: var(--color-subtext); }

.area-all {
  border: none;
  background: none;
  color: var(--color-subtext);
  text-decoration: underline;
  font-size: 0.8rem;
  cursor: pointer;
}

@keyframes pop {
  from { transform: scale(0.7); opacity: 0; }
  to { transform: scale(1); opacity: 1; }
}
</style>
