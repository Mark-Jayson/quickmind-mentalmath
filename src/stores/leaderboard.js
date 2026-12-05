import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '@/lib/api'

export const useLeaderboardStore = defineStore('leaderboard', () => {
    const entries = ref([])
    const selectedCategory = ref('2x2')
    const selectedSetSize = ref(10)
    const loading = ref(false)
    const error = ref('')

    let requestId = 0

    async function fetchLeaderboard() {
        const id = ++requestId
        loading.value = true
        error.value = ''
        try {
            const params = new URLSearchParams({
                category: selectedCategory.value,
                set_size: String(selectedSetSize.value),
            })
            const data = await api.get(`/leaderboard?${params}`)
            // Ignore responses for filters the user has already moved away from.
            if (id === requestId) entries.value = data ?? []
        } catch (err) {
            console.error('Leaderboard fetch error:', err)
            if (id === requestId) {
                entries.value = []
                error.value = err.message
            }
        } finally {
            if (id === requestId) loading.value = false
        }
    }

    function setFilters(category, setSize) {
        selectedCategory.value = category
        selectedSetSize.value = setSize
    }

    return { entries, selectedCategory, selectedSetSize, loading, error, fetchLeaderboard, setFilters }
})
