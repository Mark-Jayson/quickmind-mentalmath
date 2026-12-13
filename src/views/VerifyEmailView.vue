<template>
  <div class="acct-page">
    <div class="acct-card animate-fade-in-up">
      <p class="acct-tag">CONFIRM EMAIL</p>
      <h1>{{ title }}</h1>

      <p v-if="status === 'working'" class="acct-lead">Just a moment…</p>
      <p v-else-if="status === 'done'" class="acct-success">Thanks! Your email address is confirmed.</p>
      <p v-else class="acct-error">{{ error }}</p>

      <p class="acct-footer">
        <router-link :to="authStore.isAuthenticated ? '/dashboard' : '/login'" class="acct-link">
          {{ authStore.isAuthenticated ? 'Go to your dashboard' : 'Sign in' }}
        </router-link>
      </p>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const authStore = useAuthStore()
const status = ref('working')
const error = ref('')

const title = computed(() => ({ working: 'Confirming…', done: 'Email confirmed', failed: "That didn't work" })[status.value])

onMounted(async () => {
  const token = typeof route.query.token === 'string' ? route.query.token : ''
  if (!token) {
    status.value = 'failed'
    error.value = 'This link is incomplete. Please use the link from your email.'
    return
  }
  const { error: err } = await authStore.verifyEmail(token)
  if (err) {
    status.value = 'failed'
    error.value = err.message
  } else {
    status.value = 'done'
    authStore.markEmailVerified()
  }
})
</script>
