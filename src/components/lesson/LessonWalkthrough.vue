<template>
  <div class="wt">
    <div class="wt-stage">
      <ProblemDisplay :tokens="p.tokens" :hl="step?.hl || []" :answer="done ? p.answer : null" />
      <HeadBubble :text="hold" />
    </div>

    <SolutionSteps :steps="p.steps" :upto="shown" :current="done ? -1 : shown - 1" />

    <div class="wt-actions">
      <template v-if="!done">
        <QmButton variant="primary" @click="next">
          Next step
          <ArrowRight :size="16" />
        </QmButton>
        <QmButton variant="ghost" @click="showAll">Show all steps</QmButton>
        <span class="wt-count">Step {{ shown }} of {{ p.steps.length }}</span>
      </template>
      <template v-else>
        <p class="wt-done"><CheckCircle :size="18" /> {{ problemText(p) }} = {{ fmt(p.answer) }}</p>
        <QmButton variant="outline" @click="another">
          <Shuffle :size="16" />
          Show me another
        </QmButton>
      </template>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ArrowRight, CheckCircle, Shuffle } from 'lucide-vue-next'
import QmButton from '@/components/ui/QmButton.vue'
import ProblemDisplay from './ProblemDisplay.vue'
import HeadBubble from './HeadBubble.vue'
import SolutionSteps from './SolutionSteps.vue'
import { makeProblem, problemText, fmt } from '@/lessons/solvers'

const props = defineProps({
  solver: { type: String, required: true },
  args: { type: Array, default: () => [] },
})
const emit = defineEmits(['done'])

const p = ref(makeProblem(props.solver, props.args))
const shown = ref(1)

const done = computed(() => shown.value >= p.value.steps.length)
const step = computed(() => (done.value ? null : p.value.steps[shown.value - 1]))
const hold = computed(() => {
  for (let i = shown.value - 1; i >= 0; i--) if (p.value.steps[i].hold) return p.value.steps[i].hold
  return ''
})

function next() {
  shown.value++
  if (done.value) emit('done')
}

function showAll() {
  shown.value = p.value.steps.length
  emit('done')
}

function another() {
  p.value = makeProblem(props.solver)
  shown.value = 1
}
</script>

<style scoped>
.wt { display: flex; flex-direction: column; gap: 1.25rem; }

.wt-stage {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.9rem;
  padding: 1.5rem 1rem;
  border-radius: 14px;
  background: var(--color-workshop-alt);
}

.wt-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.6rem;
}

.wt-count {
  margin-left: auto;
  font-size: 0.75rem;
  color: var(--color-subtext);
}

.wt-done {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  font-weight: 600;
  color: var(--color-plasma-dim);
  margin-right: auto;
}
</style>
