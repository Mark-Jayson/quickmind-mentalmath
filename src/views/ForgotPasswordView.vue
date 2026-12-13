<template>
  <div class="acct-page">
    <div class="acct-card animate-fade-in-up">
      <p class="acct-tag">RESET PASSWORD</p>
      <h1>Forgot your password?</h1>

      <template v-if="sent">
        <p class="acct-success">{{ sent }}</p>
        <p class="acct-lead sent-tip">The link works for 1 hour. If you don't see the email, check your spam folder.</p>
      </template>

      <template v-else-if="!authStore.emailEnabled">
        <p class="acct-lead">
          Password reset by email isn't switched on for this site yet.
          <template v-if="authStore.contactEmail">
            Email <a :href="`mailto:${authStore.contactEmail}`" class="acct-link">{{ authStore.contactEmail }}</a> for help.
          </template>
        </p>
      </template>

      <template v-else>
        <p class="acct-lead">Enter the email you signed up with and we'll send you a link to choose a new password.</p>
        <form class="acct-form" @submit.prevent="submit">
          <QmInput id="forgot-email" v-model="email" label="Email" type="email" placeholder="you@example.com" :error="emailError" />
          <p v-if="error" class="acct-error">{{ error }}</p>
          <QmButton type="submit" variant="primary" block :loading="loading">Send reset link</QmButton>
        </form>
      </template>

      <p class="acct-footer">
        <router-link to="/login" class="acct-link">Back to sign in</router-link>
      </p>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useAuthStore } from '@/stores/auth'
import QmInput from '@/components/ui/QmInput.vue'
import QmButton from '@/components/ui/QmButton.vue'

const authStore = useAuthStore()
const email = ref('')
const emailError = ref('')
const error = ref('')
const sent = ref('')
const loading = ref(false)

async function submit() {
  emailError.value = ''
  error.value = ''
  if (!email.value.trim()) { emailError.value = 'Email is required'; return }

  loading.value = true
  const { data, error: err } = await authStore.forgotPassword(email.value.trim())
  loading.value = false
  if (err) error.value = err.message
  else sent.value = data.message
}
</script>

<style scoped>
.sent-tip { margin-top: 1rem; margin-bottom: 0; font-size: 0.88rem; }
</style>
