<template>
  <div class="lesson-page">
    <header ref="topRef" class="lesson-header">
      <router-link to="/curriculum" class="back-link">
        <ArrowLeft :size="16" />
        All lessons
      </router-link>
      <template v-if="lesson">
        <p class="lesson-tag">LESSON {{ lesson.number }} · {{ lesson.level.toUpperCase() }} · ABOUT {{ lesson.minutes }} MIN</p>
        <h1>{{ lesson.title }}</h1>
        <p class="lesson-desc">{{ lesson.tagline }}</p>
      </template>
      <h1 v-else>Lesson not found</h1>
    </header>

    <div v-if="!lesson" class="lesson-missing">
      <p>We couldn't find that lesson. It may have been renamed or removed.</p>
      <router-link to="/curriculum">
        <QmButton variant="primary">Browse the Curriculum</QmButton>
      </router-link>
    </div>

    <template v-else>
      <nav class="lesson-progress" aria-label="Lesson sections">
        <button
          v-for="(b, i) in blocks"
          :key="i"
          type="button"
          :class="['seg', { 'seg--done': i < pos, 'seg--active': i === pos, 'seg--quiz': b.type === 'quiz' }]"
          :aria-label="`${i + 1}. ${b.title}`"
          :aria-current="i === pos ? 'step' : undefined"
          :title="b.title"
          @click="go(i)"
        />
      </nav>
      <p class="block-kind">
        <component :is="KIND[block.type].icon" :size="14" />
        {{ KIND[block.type].label }}
        <span class="block-count">{{ pos + 1 }} / {{ blocks.length }}</span>
      </p>

      <section :key="`${lesson.id}-${pos}`" class="block animate-fade-in">
        <h2 v-if="block.type !== 'quiz'">{{ block.title }}</h2>
        <div v-if="block.body" class="prose" v-html="block.body" />

        <AreaModel v-if="block.type === 'area'" :a="block.a" :b="block.b" class="block-widget" />
        <LessonWalkthrough v-else-if="block.type === 'walkthrough'" :solver="block.solver" :args="block.args" class="block-widget" />
        <LessonCheck
          v-else-if="block.type === 'check'"
          :question="block.question"
          :choices="block.choices"
          :answer="block.answer"
          :explain="block.explain"
          class="block-widget"
        />
        <LessonTry v-else-if="block.type === 'try'" :solver="block.solver" :count="block.count" class="block-widget" />
        <LessonQuiz
          v-else-if="block.type === 'quiz'"
          :solver="lesson.quiz"
          :signed-in="!!authStore.user"
          :saving="completing"
          @complete="completeLesson"
          @review="go(0)"
        />

        <details v-if="block.why" class="why">
          <summary><HelpCircle :size="16" /> Why does this work?</summary>
          <div class="prose" v-html="block.why" />
        </details>
        <p v-if="block.tip" class="tip">
          <Lightbulb :size="18" class="tip-icon" />
          <span><strong>Tip:</strong> {{ block.tip }}</span>
        </p>
      </section>

      <p v-if="completionError" class="completion-error">{{ completionError }}</p>

      <div class="block-nav">
        <QmButton v-if="pos > 0" variant="ghost" @click="go(pos - 1)">
          <ArrowLeft :size="16" />
          Back
        </QmButton>
        <div class="spacer" />
        <QmButton v-if="block.type !== 'quiz'" variant="primary" @click="go(pos + 1)">
          {{ blocks[pos + 1]?.type === 'quiz' ? 'Take the quiz' : 'Continue' }}
          <ArrowRight :size="16" />
        </QmButton>
      </div>
    </template>

    <BadgeAwardOverlay
      v-if="showBadgeOverlay && newBadges.length > 0"
      :key="currentBadgeIndex"
      :badge="newBadges[currentBadgeIndex]"
      @close="handleOverlayClose"
    />
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft, ArrowRight, BookOpen, Eye, HelpCircle, Lightbulb, PencilLine, Grid2x2, Zap } from 'lucide-vue-next'
import QmButton from '@/components/ui/QmButton.vue'
import LessonQuiz from '@/components/features/LessonQuiz.vue'
import BadgeAwardOverlay from '@/components/features/BadgeAwardOverlay.vue'
import AreaModel from '@/components/lesson/AreaModel.vue'
import LessonWalkthrough from '@/components/lesson/LessonWalkthrough.vue'
import LessonCheck from '@/components/lesson/LessonCheck.vue'
import LessonTry from '@/components/lesson/LessonTry.vue'
import { LESSON_BY_ID } from '@/lessons/content'
import { useLessonsStore } from '@/stores/lessons'
import { useAuthStore } from '@/stores/auth'

const KIND = {
  explain: { label: 'Learn', icon: BookOpen },
  area: { label: 'Picture it', icon: Grid2x2 },
  walkthrough: { label: 'Worked example', icon: Eye },
  check: { label: 'Quick check', icon: HelpCircle },
  try: { label: 'Practice', icon: PencilLine },
  quiz: { label: 'Mastery quiz', icon: Zap },
}

const route = useRoute()
const router = useRouter()
const lessonsStore = useLessonsStore()
const authStore = useAuthStore()

const topRef = ref(null)
const pos = ref(0)
const newBadges = ref([])
const showBadgeOverlay = ref(false)
const currentBadgeIndex = ref(0)
const completing = ref(false)
const completionError = ref('')

const lesson = computed(() => LESSON_BY_ID[route.params.id] || null)
const blocks = computed(() => (lesson.value ? [...lesson.value.blocks, { type: 'quiz', title: 'Mastery quiz' }] : []))
const block = computed(() => blocks.value[pos.value])

// Remember where the learner got to, so coming back resumes the lesson.
const storageKey = (id) => `qm_lesson_pos_${id}`

watch(
  () => route.params.id,
  (id) => {
    const saved = Number(localStorage.getItem(storageKey(id)))
    pos.value = Number.isInteger(saved) && saved > 0 && saved < blocks.value.length ? saved : 0
    completionError.value = ''
  },
  { immediate: true },
)

function go(i) {
  pos.value = Math.max(0, Math.min(i, blocks.value.length - 1))
  localStorage.setItem(storageKey(route.params.id), String(pos.value))
  const top = topRef.value?.getBoundingClientRect().bottom ?? 0
  if (top < 0) topRef.value.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

async function completeLesson(quizScore) {
  if (completing.value) return
  completionError.value = ''
  localStorage.removeItem(storageKey(route.params.id))
  if (authStore.user) {
    completing.value = true
    const result = await lessonsStore.markComplete(route.params.id, quizScore)
    completing.value = false
    if (result.error) {
      completionError.value = `Couldn't save your progress: ${result.error.message}. Please try again.`
      return
    }
    await authStore.fetchProfile() // so the XP in the header updates

    if (result.new_badges && result.new_badges.length > 0) {
      newBadges.value = result.new_badges
      currentBadgeIndex.value = 0
      showBadgeOverlay.value = true
      return // redirect once the overlay closes
    }
  }
  router.push('/curriculum')
}

function handleOverlayClose() {
  if (currentBadgeIndex.value < newBadges.value.length - 1) {
    currentBadgeIndex.value++
  } else {
    showBadgeOverlay.value = false
    router.push('/curriculum')
  }
}
</script>

<style scoped>
.lesson-page {
  max-width: 720px;
  margin: 0 auto;
  padding: 2rem 1.5rem 4rem;
}

.back-link {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  color: var(--color-subtext);
  text-decoration: none;
  font-size: 0.78rem;
  font-weight: 500;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  margin-bottom: 1rem;
  transition: color 0.2s;
}

.back-link:hover { color: var(--color-plasma); }

.lesson-header { margin-bottom: 1.5rem; scroll-margin-top: 5rem; }

.lesson-tag {
  font-size: 0.62rem;
  font-weight: 700;
  letter-spacing: 0.16em;
  color: var(--color-plasma);
  margin-bottom: 0.5rem;
}

.lesson-header h1 { font-size: 1.75rem; margin-bottom: 0.4rem; }
.lesson-desc { color: var(--color-subtext); font-size: 0.95rem; }

.lesson-missing {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 1rem;
  color: var(--color-subtext);
}

/* Progress: one segment per section, the quiz at the end. */
.lesson-progress {
  display: flex;
  gap: 4px;
  margin-bottom: 0.75rem;
}

.seg {
  flex: 1;
  height: 8px;
  padding: 0;
  border: none;
  border-radius: 4px;
  background: var(--color-workshop-alt);
  cursor: pointer;
  transition: background 0.25s, transform 0.2s;
}

.seg:hover { transform: scaleY(1.4); }
.seg--done { background: var(--color-plasma-glow); }
.seg--active { background: var(--color-plasma); }
.seg--quiz { flex: 1.6; }

.block-kind {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  font-size: 0.7rem;
  font-weight: 700;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--color-plasma-dim);
  margin-bottom: 1rem;
}

.block-count { margin-left: auto; color: var(--color-subtext); font-weight: 600; }

.block {
  display: flex;
  flex-direction: column;
  gap: 1.1rem;
  margin-bottom: 1.75rem;
}

.block h2 { font-size: 1.35rem; }

.block-widget { margin-top: 0.25rem; }

/* Lesson text (written in src/lessons/content.js). */
.prose {
  font-size: 0.98rem;
  color: var(--color-charcoal);
  line-height: 1.75;
}

.prose :deep(p) { margin-bottom: 0.75rem; }
.prose :deep(p:last-child) { margin-bottom: 0; }
.prose :deep(strong) { color: var(--color-plasma-dim); }
.prose :deep(ol), .prose :deep(ul) { padding-left: 1.4rem; margin-bottom: 0.75rem; }
.prose :deep(li) { margin-bottom: 0.35rem; }

.prose :deep(.worked) {
  margin: 0.5rem 0 0.9rem;
  padding: 0.9rem 1.1rem;
  border-left: 3px solid var(--color-plasma);
  border-radius: 8px;
  background: var(--color-plasma-soft);
  font-family: var(--font-family-serif);
  font-size: 1.05rem;
}

.prose :deep(.worked p) { margin-bottom: 0.2rem; }

.prose :deep(.pairs) {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin: 0.25rem 0 0.9rem;
}

.prose :deep(.pair) {
  padding: 0.45rem 0.8rem;
  border-radius: 999px;
  background: var(--color-workshop-alt);
  font-family: var(--font-family-serif);
  font-size: 1.1rem;
}

.prose :deep(.codes) {
  width: 100%;
  border-collapse: collapse;
  margin: 0.5rem 0 0.9rem;
  font-size: 0.9rem;
}

.prose :deep(.codes th) {
  text-align: left;
  font-size: 0.68rem;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--color-subtext);
  padding: 0.4rem 0.6rem;
}

.prose :deep(.codes td) {
  padding: 0.5rem 0.6rem;
  border-top: 1px solid var(--color-border-light);
  vertical-align: top;
}

.prose :deep(.codes .big) {
  font-family: var(--font-family-serif);
  font-size: 1.2rem;
  font-weight: 700;
  color: var(--color-plasma-dim);
}

.why {
  border: 1px solid var(--color-border-light);
  border-radius: 10px;
  padding: 0.7rem 1rem;
  background: var(--color-workshop);
}

.why summary {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  font-weight: 600;
  font-size: 0.9rem;
  color: var(--color-subtext);
  cursor: pointer;
  list-style: none;
}

.why summary::-webkit-details-marker { display: none; }
.why[open] summary { color: var(--color-plasma-dim); margin-bottom: 0.6rem; }
.why .prose { font-size: 0.92rem; }

.tip {
  display: flex;
  gap: 0.6rem;
  padding: 0.8rem 1rem;
  border-radius: 10px;
  background: #fffbeb;
  color: var(--color-charcoal);
  font-size: 0.9rem;
  line-height: 1.55;
}

.tip-icon { color: #d97706; flex-shrink: 0; margin-top: 0.05rem; }

.block-nav {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding-top: 1.25rem;
  border-top: 1px solid var(--color-border-light);
}

.spacer { flex: 1; }

.completion-error {
  margin-bottom: 1rem;
  padding: 0.75rem 1rem;
  border-radius: 8px;
  background: rgba(248, 113, 113, 0.1);
  color: #b91c1c;
  font-size: 0.85rem;
  text-align: center;
}

@media (max-width: 480px) {
  .lesson-page { padding: 1.5rem 1rem 3rem; }
  .lesson-header h1 { font-size: 1.5rem; }
}
</style>
