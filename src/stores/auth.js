import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { api, getToken, setToken } from '@/lib/api'
import { useProfileStore } from '@/stores/profile'
import { useLessonsStore } from '@/stores/lessons'

export const useAuthStore = defineStore('auth', () => {
    const user = ref(null)
    const profile = ref(null)
    const loading = ref(false)
    const initialized = ref(false)
    const googleClientId = ref(null)

    const isAuthenticated = computed(() => !!user.value)

    let initPromise = null

    function init() {
        // Router guards may call this concurrently; only run once.
        if (!initPromise) initPromise = doInit()
        return initPromise
    }

    async function doInit() {
        const configPromise = api.get('/config')
            .then(cfg => { googleClientId.value = cfg?.google_client_id || null })
            .catch(() => { googleClientId.value = null })

        try {
            if (getToken()) {
                const data = await api.get('/auth/me')
                user.value = data.user
                profile.value = data.profile
            }
        } catch (err) {
            // Expired/invalid token or deleted account: start signed out.
            if (err.status === 401) setToken(null)
            else console.error('Auth init error:', err)
            user.value = null
            profile.value = null
        } finally {
            await configPromise
            initialized.value = true
        }
    }

    function applySession(data) {
        setToken(data.token)
        user.value = data.user
        profile.value = data.profile
    }

    async function fetchProfile() {
        if (!user.value) return
        try {
            profile.value = await api.get('/auth/profile')
        } catch (err) {
            if (err.status === 401) clearSession()
            console.error('Profile fetch error:', err)
        }
    }

    async function signUp(email, password, username, displayName) {
        loading.value = true
        try {
            const data = await api.post('/auth/signup', {
                email,
                password,
                username,
                display_name: displayName,
            })
            applySession(data)
            return { data, error: null }
        } catch (error) {
            return { data: null, error }
        } finally {
            loading.value = false
        }
    }

    async function signIn(email, password) {
        loading.value = true
        try {
            const data = await api.post('/auth/login', { email, password })
            applySession(data)
            return { data, error: null }
        } catch (error) {
            return { data: null, error }
        } finally {
            loading.value = false
        }
    }

    async function signInWithGoogle(credential) {
        loading.value = true
        try {
            const data = await api.post('/auth/google', { credential })
            applySession(data)
            return { data, error: null }
        } catch (error) {
            return { data: null, error }
        } finally {
            loading.value = false
        }
    }

    function clearSession() {
        setToken(null)
        user.value = null
        profile.value = null
    }

    async function signOut() {
        clearSession()
        // Don't leak the previous user's data to the next sign-in on this tab.
        useProfileStore().reset()
        useLessonsStore().progress = {}
        try {
            window.google?.accounts?.id?.disableAutoSelect()
        } catch {
            // Google script not loaded — nothing to do.
        }
    }

    return {
        user,
        profile,
        loading,
        initialized,
        googleClientId,
        isAuthenticated,
        init,
        fetchProfile,
        signUp,
        signIn,
        signInWithGoogle,
        signOut,
    }
})
