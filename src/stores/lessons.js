import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { api } from '@/lib/api'

export const useLessonsStore = defineStore('lessons', () => {
    const lessons = ref([])
    const progress = ref({})
    const loading = ref(false)

    const categories = computed(() => {
        const cats = {}
        for (const lesson of lessons.value) {
            if (!cats[lesson.category]) cats[lesson.category] = []
            cats[lesson.category].push(lesson)
        }
        return cats
    })

    const completedCount = computed(() => {
        return Object.values(progress.value).filter(p => p.completed).length
    })

    async function fetchLessons() {
        loading.value = true
        try {
            lessons.value = (await api.get('/lessons')) ?? []
        } catch (err) {
            console.error('Lesson fetch error:', err)
        } finally {
            loading.value = false
        }
    }

    async function fetchProgress() {
        try {
            const data = await api.get('/lessons/progress')
            const map = {}
            for (const p of data ?? []) {
                map[p.lesson_id] = p
            }
            progress.value = map
        } catch (err) {
            console.error('Progress fetch error:', err)
        }
    }

    async function markComplete(lessonId, quizScore) {
        try {
            const result = await api.post('/lessons/progress', {
                lesson_id: lessonId,
                quiz_score: quizScore,
            })

            const { new_badges: newBadges = [], ...row } = result
            progress.value[lessonId] = row

            return { data: result, error: null, new_badges: newBadges }
        } catch (error) {
            console.error('Lesson completion error:', error)
            return { data: null, error, new_badges: [] }
        }
    }

    return { lessons, progress, loading, categories, completedCount, fetchLessons, fetchProgress, markComplete }
})
