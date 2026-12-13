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
    const emailEnabled = ref(false) // password reset & verification emails are set up
    const contactEmail = ref(null)

    const isAuthenticated = computed(() => !!user.value)

    let initPromise = null

    function init() {
        // Router guards may call this concurrently; only run once.
        if (!initPromise) initPromise = doInit()
        return initPromise
    }

    async function doInit() {
        const configPromise = api.get('/config')
            .then(cfg => {
                googleClientId.value = cfg?.google_client_id || null
                emailEnabled.value = !!cfg?.email_enabled
                contactEmail.value = cfg?.contact_email || null
            })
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

    async function signUp(email, password, username, displayName, { birthYear = null, parentConsent = false } = {}) {
        loading.value = true
        try {
            const data = await api.post('/auth/signup', {
                email,
                password,
                username,
                display_name: displayName,
                birth_year: birthYear,
                parent_consent: parentConsent,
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

    // Returns { data, error } like the other actions, so views can show messages.
    async function call(fn) {
        try {
            return { data: await fn(), error: null }
        } catch (error) {
            return { data: null, error }
        }
    }

    const forgotPassword = (email) => call(() => api.post('/auth/forgot-password', { email }))
    const verifyEmail = (token) => call(() => api.post('/auth/verify-email', { token }))
    const resendVerification = () => call(() => api.post('/auth/resend-verification'))

    async function resetPassword(token, password) {
        const result = await call(() => api.post('/auth/reset-password', { token, password }))
        if (result.data) applySession(result.data)
        return result
    }

    async function changePassword(currentPassword, newPassword) {
        const result = await call(() => api.post('/auth/change-password', {
            current_password: currentPassword || null,
            new_password: newPassword,
        }))
        if (result.data) applySession(result.data) // keeps this device signed in
        return result
    }

    async function updateProfile(updates) {
        const result = await call(() => api.put('/auth/profile', updates))
        if (result.data) profile.value = result.data
        return result
    }

    async function deleteAccount({ password = null, confirmUsername = null }) {
        const result = await call(() => api.post('/auth/delete-account', {
            password,
            confirm_username: confirmUsername,
        }))
        if (!result.error) await signOut()
        return result
    }

    function markEmailVerified() {
        if (user.value) user.value = { ...user.value, email_verified: true }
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
        emailEnabled,
        contactEmail,
        isAuthenticated,
        init,
        fetchProfile,
        signUp,
        signIn,
        signInWithGoogle,
        signOut,
        forgotPassword,
        resetPassword,
        verifyEmail,
        resendVerification,
        changePassword,
        updateProfile,
        deleteAccount,
        markEmailVerified,
    }
})
