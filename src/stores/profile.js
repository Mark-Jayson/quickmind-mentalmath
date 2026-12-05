import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { api } from '@/lib/api'

export const useProfileStore = defineStore('profile', () => {
    const profile = ref(null)
    const badges = ref([])
    const allBadges = ref([])
    const loading = ref(false)

    const xp = computed(() => profile.value?.xp ?? 0)

    async function fetchAllBadges() {
        try {
            allBadges.value = (await api.get('/badges/all')) ?? []
        } catch (err) {
            console.error('All badges fetch error:', err)
        }
    }

    async function fetchProfile() {
        loading.value = true
        try {
            profile.value = await api.get('/auth/profile')
        } catch (err) {
            console.error('Profile fetch error:', err)
        } finally {
            loading.value = false
        }
    }

    async function fetchBadges() {
        try {
            // Each row is a badge plus earned_at and metadata (e.g. medal category).
            badges.value = (await api.get('/badges')) ?? []
        } catch (err) {
            console.error('Badge fetch error:', err)
        }
    }

    async function updateProfile(updates) {
        loading.value = true
        try {
            const data = await api.put('/auth/profile', updates)
            profile.value = data
            return { data, error: null }
        } catch (error) {
            return { data: null, error }
        } finally {
            loading.value = false
        }
    }

    function reset() {
        profile.value = null
        badges.value = []
    }

    return { profile, badges, allBadges, loading, xp, fetchProfile, fetchBadges, fetchAllBadges, updateProfile, reset }
})
