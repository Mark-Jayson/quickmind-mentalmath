<template>
  <div class="acct-page">
    <div class="acct-card animate-fade-in-up">
      <p class="acct-tag">RESET PASSWORD</p>
      <h1>Choose a new password</h1>

      <template v-if="!token">
        <p class="acct-error">This link is incomplete. Please use the link from your email, or request a new one.</p>
      </template>

      <form v-else class="acct-form" @submit.prevent="submit">
        <p class="acct-lead">This also signs you out on your other devices.</p>
        <QmInput id="reset-password" v-model="password" label="New password" type="password" placeholder="Min 8 characters" :error="passwordError" />
        <QmInput id="reset-confirm" v-model="confirm" label="Type it again" type="password" :error="confirmError" />
        <p v-if="error" class="acct-error">{{ error }}</p>
        <QmButton type="submit" variant="primary" block :loading="loading">Save password and sign in</QmButton>
      </form>

      <p class="acct-footer">
        <router-link to="/forgot-password" class="acct-link">Request a new link</router-link>
      </p>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import QmInput from '@/components/ui/QmInput.vue'
import QmButton from '@/components/ui/QmButton.vue'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

const token = typeof route.query.token === 'string' ? route.query.token : ''
const password = ref('')
const confirm = ref('')
const passwordError = ref('')
const confirmError = ref('')
const error = ref('')
const loading = ref(false)

async function submit() {
  passwordError.value = ''
  confirmError.value = ''
  error.value = ''
  if (password.value.length < 8) { passwordError.value = 'Must be at least 8 characters'; return }
  if (password.value !== confirm.value) { confirmError.value = "The passwords don't match"; return }

  loading.value = true
  const { error: err } = await authStore.resetPassword(token, password.value)
  loading.value = false
  if (err) { error.value = err.message; return }
  router.replace('/dashboard')
}
</script>
