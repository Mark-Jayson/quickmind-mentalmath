<template>
  <div class="auth-page">
    <div class="auth-card animate-fade-in-up">
      <div class="auth-header">
        <p class="auth-tag">CREATE ACCOUNT</p>
        <h1>Get Started</h1>
        <hr class="plasma-line" />
      </div>

      <template v-if="authStore.googleClientId">
        <div class="social-login">
          <GoogleSignInButton
            :client-id="authStore.googleClientId"
            text="signup_with"
            @credential="handleGoogleCredential"
          />
        </div>

        <div class="divider">
          <span>OR</span>
        </div>
      </template>

      <form @submit.prevent="handleSignup" class="auth-form">
        <QmInput
          id="signup-fullname"
          v-model="fullName"
          label="Full Name"
          placeholder="Arthur Benjamin"
          :error="fullNameError"
        />
        <QmInput
          id="signup-username"
          v-model="username"
          label="Username"
          placeholder="mathlympian"
          :error="usernameError"
        />
        <QmInput
          id="signup-email"
          v-model="email"
          label="Email"
          type="email"
          placeholder="you@example.com"
          :error="emailError"
        />
        <QmInput
          id="signup-password"
          v-model="password"
          label="Password"
          type="password"
          placeholder="Min 8 characters"
          :error="passwordError"
        />

        <p v-if="serverError" class="server-error">{{ serverError }}</p>

        <QmButton type="submit" variant="primary" block :loading="loading">Create Account</QmButton>
      </form>

      <p class="auth-footer">
        Already have an account?
        <router-link to="/login" class="auth-link">Sign in</router-link>
      </p>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import QmInput from '@/components/ui/QmInput.vue'
import QmButton from '@/components/ui/QmButton.vue'
import GoogleSignInButton from '@/components/features/GoogleSignInButton.vue'

const router = useRouter()
const authStore = useAuthStore()

const fullName = ref('')
const username = ref('')
const email = ref('')
const password = ref('')
const fullNameError = ref('')
const usernameError = ref('')
const emailError = ref('')
const passwordError = ref('')
const serverError = ref('')
const loading = ref(false)

async function handleSignup() {
  fullNameError.value = ''
  usernameError.value = ''
  emailError.value = ''
  passwordError.value = ''
  serverError.value = ''

  const name = fullName.value.trim()
  const handle = username.value.trim()

  if (!name) { fullNameError.value = 'Full Name is required'; return }
  if (!handle) { usernameError.value = 'Username is required'; return }
  if (!/^[A-Za-z0-9_.]{3,30}$/.test(handle)) {
    usernameError.value = '3–30 characters: letters, numbers, _ or .'
    return
  }
  if (!email.value.trim()) { emailError.value = 'Email is required'; return }
  if (password.value.length < 8) { passwordError.value = 'Must be at least 8 characters'; return }

  loading.value = true
  try {
    const { error } = await authStore.signUp(email.value.trim(), password.value, handle, name)
    if (error) throw error
    router.push('/dashboard')
  } catch (err) {
    serverError.value = err.message || 'Sign up failed'
  } finally {
    loading.value = false
  }
}

async function handleGoogleCredential(credential) {
  serverError.value = ''
  loading.value = true
  try {
    const { error } = await authStore.signInWithGoogle(credential)
    if (error) throw error
    router.push('/dashboard')
  } catch (err) {
    serverError.value = err.message || 'Google sign up failed'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.auth-page {
  min-height: calc(100vh - 64px);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 2rem 1.5rem;
  background: var(--color-workshop-alt);
}

.auth-card {
  width: 100%;
  max-width: 420px;
  background: var(--color-workshop);
  border: 1px solid var(--color-border-light);
  border-radius: 12px;
  padding: 2.5rem;
  box-shadow: var(--shadow-elevation-3);
}

.auth-header { margin-bottom: 2rem; }

.auth-tag {
  font-size: 0.62rem;
  font-weight: 700;
  letter-spacing: 0.2em;
  color: var(--color-plasma);
  margin-bottom: 0.5rem;
}

.auth-header h1 { font-size: 1.75rem; }

.auth-form {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}

.success-msg {
  padding: 1.25rem;
  background: var(--color-plasma-soft);
  border: 1px solid rgba(107, 191, 142, 0.3);
  border-radius: 8px;
  font-size: 0.88rem;
  color: var(--color-plasma-dim);
  line-height: 1.6;
}

.server-error {
  font-size: 0.82rem;
  color: var(--color-error);
  text-align: center;
  padding: 0.6rem;
  background: rgba(248, 113, 113, 0.08);
  border-radius: 6px;
}

.auth-footer {
  margin-top: 1.5rem;
  text-align: center;
  font-size: 0.82rem;
  color: var(--color-subtext);
}

.auth-link {
  color: var(--color-plasma);
  text-decoration: none;
  font-weight: 600;
}

.auth-link:hover { text-decoration: underline; }

.social-login {
  margin-bottom: 1.5rem;
}

.social-icon {
  width: 18px;
  height: 18px;
  margin-right: 0.5rem;
}

.divider {
  display: flex;
  align-items: center;
  text-align: center;
  margin: 1.5rem 0;
  color: var(--color-subtext);
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.1em;
}

.divider::before,
.divider::after {
  content: '';
  flex: 1;
  border-bottom: 1px solid var(--color-border-light);
}

.divider::before {
  margin-right: 1em;
}

.divider::after {
  margin-left: 1em;
}
</style>
