<template>
  <div class="lesson-quiz">
    <div v-if="state === 'intro'" class="quiz-intro animate-fade-in">
      <div class="quiz-icon"><Zap :size="30" /></div>
      <h3>Mastery Quiz</h3>
      <p>
        {{ count }} questions. Get <strong>{{ pass }} or more</strong> right to complete the lesson.
        If you miss one, you'll see how to solve it.
      </p>
      <QmButton variant="primary" block @click="startQuiz">Start Quiz</QmButton>
      <button type="button" class="quiz-link" @click="$emit('review')">Review the lesson first</button>
    </div>

    <div v-else-if="state === 'playing' || state === 'feedback'" class="quiz-playing">
      <div class="quiz-header">
        <span class="step-count">Question {{ index + 1 }} of {{ count }}</span>
        <div class="quiz-dots" aria-hidden="true">
          <span
            v-for="(q, i) in questions"
            :key="i"
            :class="['quiz-dot', {
              'quiz-dot--right': results[i] === true,
              'quiz-dot--wrong': results[i] === false,
              'quiz-dot--current': i === index,
            }]"
          />
        </div>
      </div>

      <div class="quiz-stage">
        <ProblemDisplay
          :tokens="current.tokens"
          :answer="state === 'feedback' || flashRight ? current.answer : null"
        />
      </div>

      <template v-if="state === 'playing'">
        <div class="quiz-input">
          <AnswerInput
            ref="inputRef"
            :key="index"
            v-model="answer"
            :kind="current.kind"
            :state="flashRight ? 'right' : 'idle'"
            :disabled="flashRight"
            @submit="submit"
          />
        </div>
        <p class="quiz-flash" :class="{ 'quiz-flash--on': flashRight }">Correct!</p>
      </template>

      <div v-else class="quiz-feedback animate-fade-in">
        <p class="quiz-miss">
          <XCircle :size="18" />
          Not quite. You said <strong>{{ lastGiven }}</strong>; the answer is <strong>{{ fmt(current.answer) }}</strong>.
        </p>
        <p class="quiz-how">Here's how:</p>
        <SolutionSteps :steps="current.steps" />
        <QmButton variant="primary" block @click="next">
          {{ index + 1 < count ? 'Next question' : 'See my result' }}
        </QmButton>
      </div>
    </div>

    <div v-else-if="state === 'failed'" class="quiz-result failed animate-fade-in">
      <div class="result-icon"><RotateCcw :size="44" /></div>
      <h3>So close!</h3>
      <p>You got {{ score }} out of {{ count }}. You need {{ pass }} to pass. Each try gets easier.</p>
      <QmButton variant="primary" block @click="startQuiz">Try Again</QmButton>
      <button type="button" class="quiz-link" @click="$emit('review')">Review the lesson</button>
    </div>

    <div v-else-if="state === 'passed'" class="quiz-result passed animate-fade-in">
      <div class="result-icon"><CheckCircle :size="44" /></div>
      <h3>{{ score === count ? 'Perfect score!' : 'Lesson complete!' }}</h3>
      <p>
        You got {{ score }} out of {{ count }}.
        <template v-if="signedIn">That's 50 XP for you.</template>
        <template v-else>Create a free account to save your progress and earn XP.</template>
      </p>
      <QmButton variant="primary" block :loading="saving" @click="$emit('complete', score)">Finish Lesson</QmButton>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, nextTick } from 'vue'
import { Zap, CheckCircle, XCircle, RotateCcw } from 'lucide-vue-next'
import QmButton from '@/components/ui/QmButton.vue'
import ProblemDisplay from '@/components/lesson/ProblemDisplay.vue'
import SolutionSteps from '@/components/lesson/SolutionSteps.vue'
import AnswerInput from '@/components/lesson/AnswerInput.vue'
import { makeProblem, isCorrect, fmt } from '@/lessons/solvers'

const props = defineProps({
  solver: { type: String, required: true },
  count: { type: Number, default: 10 },
  pass: { type: Number, default: 8 },
  signedIn: { type: Boolean, default: false },
  saving: { type: Boolean, default: false },
})
defineEmits(['complete', 'review'])

const state = ref('intro') // intro | playing | feedback | passed | failed
const questions = ref([])
const results = ref([])
const index = ref(0)
const answer = ref('')
const lastGiven = ref('')
const flashRight = ref(false)
const inputRef = ref(null)

const current = computed(() => questions.value[index.value])
const score = computed(() => results.value.filter(Boolean).length)

function startQuiz() {
  questions.value = Array.from({ length: props.count }, () => makeProblem(props.solver))
  results.value = []
  index.value = 0
  answer.value = ''
  state.value = 'playing'
}

function submit(given) {
  if (flashRight.value) return
  const right = isCorrect(current.value.kind, given, current.value.answer)
  results.value[index.value] = right
  lastGiven.value = given
  if (right) {
    flashRight.value = true
    setTimeout(() => {
      flashRight.value = false
      next()
    }, 650)
  } else {
    state.value = 'feedback'
  }
}

function next() {
  if (index.value + 1 >= props.count) {
    state.value = score.value >= props.pass ? 'passed' : 'failed'
    return
  }
  index.value++
  answer.value = ''
  state.value = 'playing'
  nextTick(() => inputRef.value?.focus())
}
</script>

<style scoped>
.lesson-quiz {
  padding: 2rem;
  background: var(--color-background, var(--color-workshop));
  border: 1px solid var(--color-border-light);
  border-radius: 16px;
  text-align: center;
  box-shadow: var(--shadow-elevation-2);
}

.quiz-icon, .result-icon {
  width: 64px;
  height: 64px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 1.25rem;
}

.quiz-icon { background: var(--color-plasma-soft); color: var(--color-plasma); }

.quiz-intro h3, .quiz-result h3 { font-size: 1.5rem; margin-bottom: 0.75rem; }

.quiz-intro p, .quiz-result p {
  color: var(--color-subtext);
  margin-bottom: 1.75rem;
  line-height: 1.6;
}

.quiz-link {
  margin-top: 0.9rem;
  border: none;
  background: none;
  color: var(--color-subtext);
  text-decoration: underline;
  font-size: 0.85rem;
  cursor: pointer;
}

.quiz-header {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.6rem;
  margin-bottom: 1.5rem;
}

.step-count {
  font-size: 0.72rem;
  font-weight: 700;
  color: var(--color-plasma);
  text-transform: uppercase;
  letter-spacing: 0.1em;
}

.quiz-dots { display: flex; gap: 0.35rem; flex-wrap: wrap; justify-content: center; }

.quiz-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--color-workshop-alt);
  transition: background 0.2s, transform 0.2s;
}

.quiz-dot--current { box-shadow: 0 0 0 2px var(--color-plasma); transform: scale(1.15); }
.quiz-dot--right { background: var(--color-success); }
.quiz-dot--wrong { background: var(--color-error); }

.quiz-stage {
  padding: 1.75rem 1rem;
  border-radius: 14px;
  background: var(--color-workshop-alt);
  margin-bottom: 1.25rem;
}

.quiz-input { display: flex; justify-content: center; }

.quiz-flash {
  margin-top: 0.75rem;
  height: 1.3rem;
  font-weight: 700;
  color: #059669;
  opacity: 0;
  transition: opacity 0.15s;
}

.quiz-flash--on { opacity: 1; }

.quiz-feedback { display: flex; flex-direction: column; gap: 0.75rem; text-align: left; }

.quiz-miss {
  display: flex;
  align-items: flex-start;
  gap: 0.45rem;
  padding: 0.75rem 1rem;
  border-radius: 10px;
  background: #fef2f2;
  color: var(--color-charcoal);
  line-height: 1.5;
}

.quiz-miss svg { color: var(--color-error); flex-shrink: 0; margin-top: 0.15rem; }

.quiz-how {
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--color-subtext);
}

.result-icon { margin-bottom: 1rem; }
.passed .result-icon { background: #ecfdf5; color: #059669; }
.failed .result-icon { background: #fffbeb; color: #d97706; }

@media (max-width: 480px) {
  .lesson-quiz { padding: 1.25rem; }
}
</style>
