<template>
  <div class="try">
    <div class="try-top">
      <span class="try-count">
        <template v-if="solved < count || (finished && solved === count)">Problem {{ solved + (finished ? 0 : 1) }} of {{ count }}</template>
        <template v-else>Bonus practice</template>
      </span>
      <button v-if="!finished" type="button" class="try-mode" @click="toggleMode">
        <component :is="mode === 'guided' ? Zap : Footprints" :size="14" />
        {{ mode === 'guided' ? 'Let me do it in my head' : 'Guide me step by step' }}
      </button>
    </div>

    <div class="try-stage">
      <ProblemDisplay :tokens="p.tokens" :hl="mode === 'guided' ? cur?.hl || [] : []" :answer="finished ? p.answer : null" />
      <HeadBubble v-if="mode === 'guided'" :text="hold" />
    </div>

    <!-- Guided: one small step at a time -->
    <template v-if="mode === 'guided'">
      <SolutionSteps v-if="pos > 0" :steps="p.steps" :upto="pos" />
      <div v-if="cur" class="try-prompt">
        <p class="try-say">{{ cur.say }}</p>
        <div class="try-row">
          <span v-if="cur.expr || isLast" class="try-expr">{{ cur.expr ? `${cur.expr} =` : 'Answer:' }}</span>
          <AnswerInput
            ref="inputRef"
            :key="`${round}-${pos}`"
            v-model="input"
            :kind="cur.kind"
            :allow-negative="false"
            :state="inputState"
            :disabled="revealed"
            @submit="checkStep"
          />
        </div>
        <p v-if="message" :class="['try-msg', `try-msg--${messageType}`]">{{ message }}</p>
        <QmButton v-if="revealed" variant="primary" size="sm" @click="advance">Got it, next step</QmButton>
      </div>
    </template>

    <!-- Solo: just the answer -->
    <div v-else-if="!finished" class="try-prompt">
      <p class="try-say">Work it out in your head, then type the answer.</p>
      <AnswerInput
        ref="inputRef"
        :key="`solo-${round}`"
        v-model="input"
        :kind="p.kind"
        :state="inputState"
        @submit="checkSolo"
      />
      <p v-if="message" :class="['try-msg', `try-msg--${messageType}`]">{{ message }}</p>
    </div>

    <div v-if="finished" class="try-done">
      <p class="try-done-msg">
        <PartyPopper :size="18" />
        {{ doneMessage }}
      </p>
      <QmButton variant="primary" @click="nextProblem">
        {{ solved < count ? 'Next problem' : 'Another one' }}
        <ArrowRight :size="16" />
      </QmButton>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, nextTick } from 'vue'
import { ArrowRight, PartyPopper, Zap, Footprints } from 'lucide-vue-next'
import QmButton from '@/components/ui/QmButton.vue'
import ProblemDisplay from './ProblemDisplay.vue'
import HeadBubble from './HeadBubble.vue'
import SolutionSteps from './SolutionSteps.vue'
import AnswerInput from './AnswerInput.vue'
import { makeProblem, isCorrect, fmt } from '@/lessons/solvers'

const props = defineProps({
  solver: { type: String, required: true },
  count: { type: Number, default: 3 },
})
const emit = defineEmits(['done'])

const PRAISE = ['Nice work!', 'Spot on!', 'You got it!', 'Brilliant!', 'Great thinking!']

const p = ref(makeProblem(props.solver))
const mode = ref('guided') // the first problem is guided; later ones start "in your head"
const pos = ref(0) // index of the step being asked
const input = ref('')
const inputRef = ref(null)
const wrong = ref(0)
const revealed = ref(false)
const message = ref('')
const messageType = ref('info')
const inputState = ref('idle')
const finished = ref(false)
const solved = ref(0)
const round = ref(0)
const usedHelp = ref(false)

skipInfoSteps()

const cur = computed(() => (finished.value ? null : p.value.steps[pos.value]))
const isLast = computed(() => pos.value === p.value.steps.length - 1)
const hold = computed(() => {
  for (let i = pos.value - 1; i >= 0; i--) if (p.value.steps[i].hold) return p.value.steps[i].hold
  return ''
})
const doneMessage = computed(() => {
  const praise = PRAISE[solved.value % PRAISE.length]
  return usedHelp.value
    ? `Solved: ${fmt(p.value.answer)}. Try the next one in your head if you can.`
    : `${praise} ${fmt(p.value.answer)} is right.`
})

/** Steps without a value are explanations: show them, don't ask them. */
function skipInfoSteps() {
  while (pos.value < p.value.steps.length && p.value.steps[pos.value].value === undefined) pos.value++
}

function resetInput() {
  input.value = ''
  wrong.value = 0
  revealed.value = false
  inputState.value = 'idle'
}

function say(text, type = 'info') {
  message.value = text
  messageType.value = type
}

function flash(state) {
  inputState.value = 'idle'
  requestAnimationFrame(() => { inputState.value = state })
}

function checkStep(given) {
  const step = cur.value
  if (isCorrect(step.kind, given, step.value)) {
    say('')
    advance()
    return
  }
  wrong.value++
  usedHelp.value = true
  flash('wrong')
  if (wrong.value >= 2) {
    input.value = String(fmt(step.value))
    revealed.value = true
    say(`It's ${fmt(step.value)}. Have a look, then carry on.`, 'reveal')
  } else {
    say(step.hint ? `Not quite. Hint: ${step.hint}` : 'Not quite. Have another go.', 'wrong')
    input.value = ''
  }
}

function advance() {
  pos.value++
  skipInfoSteps()
  resetInput()
  if (pos.value >= p.value.steps.length) complete()
  else nextTick(() => inputRef.value?.focus())
}

function checkSolo(given) {
  if (isCorrect(p.value.kind, given, p.value.answer)) {
    say('')
    complete()
    return
  }
  usedHelp.value = true
  mode.value = 'guided'
  pos.value = 0
  skipInfoSteps()
  resetInput()
  say(`Not quite (you said ${given}). Let's go through it step by step.`, 'wrong')
}

function complete() {
  finished.value = true
  pos.value = p.value.steps.length
  solved.value++
  if (solved.value === props.count) emit('done')
}

function nextProblem() {
  p.value = makeProblem(props.solver)
  finished.value = false
  usedHelp.value = false
  mode.value = 'solo'
  pos.value = 0
  round.value++
  skipInfoSteps()
  resetInput()
  say('')
}

function toggleMode() {
  mode.value = mode.value === 'guided' ? 'solo' : 'guided'
  pos.value = 0
  skipInfoSteps()
  resetInput()
  say('')
  if (mode.value === 'guided') usedHelp.value = true
}
</script>

<style scoped>
.try { display: flex; flex-direction: column; gap: 1rem; }

.try-top {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 0.5rem;
}

.try-count {
  font-size: 0.7rem;
  font-weight: 700;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--color-plasma);
}

.try-mode {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  border: 1px solid var(--color-border-light);
  background: var(--color-workshop);
  border-radius: 999px;
  padding: 0.35rem 0.8rem;
  font-size: 0.78rem;
  color: var(--color-subtext);
  cursor: pointer;
}

.try-mode:hover { border-color: var(--color-plasma); color: var(--color-plasma-dim); }

.try-stage {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.9rem;
  padding: 1.5rem 1rem;
  border-radius: 14px;
  background: var(--color-workshop-alt);
}

.try-prompt {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 0.7rem;
  padding: 1rem;
  border: 2px solid var(--color-plasma);
  border-radius: 12px;
  background: var(--color-workshop);
}

.try-say { font-size: 0.95rem; color: var(--color-charcoal); line-height: 1.5; }

.try-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.6rem;
  width: 100%;
}

.try-expr {
  font-family: var(--font-family-serif);
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--color-charcoal);
  white-space: nowrap;
}

.try-msg { font-size: 0.88rem; line-height: 1.5; }
.try-msg--wrong { color: #b91c1c; }
.try-msg--reveal { color: var(--color-charcoal); background: #fffbeb; padding: 0.4rem 0.7rem; border-radius: 8px; }
.try-msg--info { color: var(--color-subtext); }

.try-done {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 1rem;
  border-radius: 12px;
  background: var(--color-plasma-soft);
}

.try-done-msg {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  font-weight: 600;
  color: var(--color-plasma-dim);
}
</style>
