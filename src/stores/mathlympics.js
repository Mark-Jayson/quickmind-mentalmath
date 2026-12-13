import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { api } from '@/lib/api'
import { useAuthStore } from '@/stores/auth'

export const useMathlympicsStore = defineStore('mathlympics', () => {
    const authStore = useAuthStore()
    // State machine: idle → configuring → starting → playing → reviewing
    const state = ref('idle')
    const category = ref('2x2')
    const setSize = ref(10)
    const gameId = ref(null)
    const questions = ref([]) // [{ display, text }] — the server keeps the answers
    const answers = ref([])
    const lapTimes = ref([])
    const currentIndex = ref(0)
    const lapStart = ref(null)
    const startError = ref('')
    const saveError = ref('')
    const saving = ref(false)
    const result = ref(null) // the server's marking of the finished game

    const currentQuestion = computed(() => questions.value[currentIndex.value] ?? null)
    const isComplete = computed(() => currentIndex.value >= questions.value.length && questions.value.length > 0)
    const progress = computed(() => questions.value.length > 0 ? currentIndex.value / questions.value.length : 0)

    // Everything below comes from the server once the game is submitted.
    const score = computed(() => result.value?.score ?? 0)
    const accuracy = computed(() => result.value?.accuracy ?? 0)
    const totalTimeMs = computed(() => result.value?.total_time_ms ?? lapTimes.value.reduce((sum, t) => sum + t, 0))
    const avgTimeMs = computed(() => result.value?.avg_time_ms ?? 0)
    const results = computed(() => result.value?.detail ?? [])

    function configure(cat, size) {
        category.value = cat
        setSize.value = size
        state.value = 'configuring'
    }

    /** Ask the server for a new set of questions. Returns true when the game can begin. */
    async function startGame() {
        startError.value = ''
        saveError.value = ''
        result.value = null
        state.value = 'starting'
        try {
            const game = await api.post('/mathlympics/start', { category: category.value, set_size: setSize.value })
            gameId.value = game.game_id
            questions.value = game.questions
        } catch (error) {
            startError.value = `Couldn't start the game: ${error.message}`
            state.value = 'configuring'
            return false
        }
        answers.value = []
        lapTimes.value = []
        currentIndex.value = 0
        lapStart.value = performance.now()
        state.value = 'playing'
        return true
    }

    async function saveSession() {
        saveError.value = ''
        saving.value = true
        try {
            const saved = await api.post('/mathlympics/submit', {
                game_id: gameId.value,
                answers: answers.value,
                times_ms: lapTimes.value,
            })
            result.value = saved
            await authStore.fetchProfile() // XP may have changed
            return { new_badges: saved.new_badges || [] }
        } catch (error) {
            console.error('Session submit error:', error)
            saveError.value = `Your result couldn't be saved: ${error.message}`
            return { new_badges: [] }
        } finally {
            saving.value = false
        }
    }

    async function submitSession() {
        if (currentIndex.value >= questions.value.length) {
            state.value = 'reviewing'
            return await saveSession()
        }
        return { new_badges: [] }
    }

    function submitAnswer(answer) {
        const now = performance.now()
        answers.value.push(answer)
        lapTimes.value.push(Math.round(now - lapStart.value))
        lapStart.value = now
        currentIndex.value++
    }

    function reset() {
        state.value = 'idle'
        gameId.value = null
        questions.value = []
        answers.value = []
        lapTimes.value = []
        currentIndex.value = 0
        lapStart.value = null
        result.value = null
        saveError.value = ''
        startError.value = ''
    }

    const isPlaying = computed(() => state.value === 'playing')
    // Set by router guard when user tries to navigate away during a game
    const pendingNavigation = ref(null)

    return {
        state,
        category,
        setSize,
        questions,
        answers,
        lapTimes,
        currentIndex,
        currentQuestion,
        isComplete,
        progress,
        score,
        accuracy,
        totalTimeMs,
        avgTimeMs,
        results,
        result,
        saving,
        startError,
        saveError,
        isPlaying,
        pendingNavigation,
        configure,
        startGame,
        submitAnswer,
        submitSession,
        saveSession,
        reset,
    }
})
