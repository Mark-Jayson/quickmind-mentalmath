<template>
  <div class="auth-page">
    <div class="auth-card animate-fade-in-up">
      <div class="auth-header">
        <p class="auth-tag">CREATE ACCOUNT</p>
        <h1>{{ isChild ? 'Set up a kid’s account' : 'Get Started' }}</h1>
        <hr class="plasma-line" />
      </div>

      <!-- Step 1: a neutral age question (decides what the rest of the form asks) -->
      <form v-if="step === 'age'" class="auth-form" @submit.prevent="confirmAge">
        <div>
          <label class="acct-label" for="signup-birth-year">What year were you born?</label>
          <select id="signup-birth-year" v-model="birthYear" class="acct-select">
            <option value="" disabled>Select a year</option>
            <option v-for="y in years" :key="y" :value="y">{{ y }}</option>
          </select>
          <p v-if="ageError" class="field-error">{{ ageError }}</p>
        </div>
        <QmButton type="submit" variant="primary" block>Continue</QmButton>
      </form>

      <template v-else>
        <div v-if="isChild" class="acct-note kid-note">
          Kids under 13 need a <strong>parent or guardian</strong> to create their account.
          Parent: please fill this in with <strong>your</strong> email. Your child's account
          stays off public leaderboards unless you turn it on in Settings.
        </div>

        <template v-if="authStore.googleClientId && !isChild">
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
            :label="isChild ? 'Child’s first name' : 'Your name'"
            :placeholder="isChild ? 'Sam' : 'Your name'"
            hint="Only shown to you, on your dashboard."
            :error="fullNameError"
          />
          <QmInput
            id="signup-username"
            v-model="username"
            label="Username"
            placeholder="mathlympian"
            :hint="isChild ? 'Pick a nickname, not a real name.' : 'Shown on the leaderboard.'"
            :error="usernameError"
          />
          <QmInput
            id="signup-email"
            v-model="email"
            :label="isChild ? 'Parent’s email' : 'Email'"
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

          <label class="acct-check">
            <input v-model="agreed" type="checkbox" />
            <span v-if="isChild">
              I'm this child's parent or guardian, and I agree to the
              <router-link to="/terms" target="_blank" class="auth-link">Terms</router-link> and
              <router-link to="/privacy" target="_blank" class="auth-link">Privacy Policy</router-link>.
            </span>
            <span v-else>
              I agree to the
              <router-link to="/terms" target="_blank" class="auth-link">Terms</router-link> and
              <router-link to="/privacy" target="_blank" class="auth-link">Privacy Policy</router-link>.
            </span>
          </label>

          <p v-if="serverError" class="server-error">{{ serverError }}</p>

          <QmButton type="submit" variant="primary" block :loading="loading">Create Account</QmButton>
          <button type="button" class="back-btn" @click="step = 'age'">← Change birth year</button>
        </form>
      </template>

      <p class="auth-footer">
        Already have an account?
        <router-link to="/login" class="auth-link">Sign in</router-link>
      </p>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import QmInput from '@/components/ui/QmInput.vue'
import QmButton from '@/components/ui/QmButton.vue'
import GoogleSignInButton from '@/components/features/GoogleSignInButton.vue'

const router = useRouter()
const authStore = useAuthStore()

const thisYear = new Date().getFullYear()
const years = Array.from({ length: 100 }, (_, i) => thisYear - 3 - i)

const step = ref('age')
const birthYear = ref('')
const ageError = ref('')
const fullName = ref('')
const username = ref('')
const email = ref('')
const password = ref('')
const agreed = ref(false)
const fullNameError = ref('')
const usernameError = ref('')
const emailError = ref('')
const passwordError = ref('')
const serverError = ref('')
const loading = ref(false)

// Same rule as the server: anyone who might still be 12 counts as a child.
const isChild = computed(() => step.value === 'details' && !!birthYear.value && thisYear - birthYear.value <= 13)

function confirmAge() {
  ageError.value = ''
  if (!birthYear.value) { ageError.value = 'Please choose a year'; return }
  agreed.value = false
  step.value = 'details'
}

async function handleSignup() {
  fullNameError.value = ''
  usernameError.value = ''
  emailError.value = ''
  passwordError.value = ''
  serverError.value = ''

  const name = fullName.value.trim()
  const handle = username.value.trim()

  if (!name) { fullNameError.value = 'Please enter a name'; return }
  if (!handle) { usernameError.value = 'Username is required'; return }
  if (!/^[A-Za-z0-9_.]{3,30}$/.test(handle)) {
    usernameError.value = '3–30 characters: letters, numbers, _ or .'
    return
  }
  if (!email.value.trim()) { emailError.value = 'Email is required'; return }
  if (password.value.length < 8) { passwordError.value = 'Must be at least 8 characters'; return }
  if (!agreed.value) {
    serverError.value = isChild.value
      ? 'A parent or guardian needs to tick the box to agree.'
      : 'Please tick the box to agree to the Terms and Privacy Policy.'
    return
  }

  loading.value = true
  try {
    const { error } = await authStore.signUp(email.value.trim(), password.value, handle, name, {
      birthYear: Number(birthYear.value),
      parentConsent: isChild.value && agreed.value,
    })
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

.kid-note { margin-bottom: 1.5rem; }

.field-error {
  font-size: 0.78rem;
  color: var(--color-error);
  margin-top: 0.4rem;
}

.back-btn {
  background: none;
  border: none;
  color: var(--color-subtext);
  font-size: 0.85rem;
  cursor: pointer;
  padding: 0.25rem;
}

.back-btn:hover { color: var(--color-charcoal); }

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
