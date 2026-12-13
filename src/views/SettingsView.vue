<template>
  <div class="settings-page">
    <header class="settings-header">
      <p class="settings-tag">SETTINGS</p>
      <h1>Your account</h1>
      <hr class="plasma-line" />
    </header>

    <!-- Profile -->
    <section class="settings-card">
      <h2>Profile</h2>
      <form class="acct-form" @submit.prevent="saveProfile">
        <QmInput id="set-display" v-model="displayName" label="Name" hint="Only shown to you, on your dashboard." :error="profileErrors.display_name" />
        <QmInput id="set-username" v-model="username" label="Username" hint="Shown on the leaderboard. 3–30 letters, numbers, _ or ." :error="profileErrors.username" />
        <p v-if="profileMsg" :class="profileOk ? 'acct-success' : 'acct-error'">{{ profileMsg }}</p>
        <div><QmButton type="submit" variant="primary" :loading="savingProfile">Save profile</QmButton></div>
      </form>
    </section>

    <!-- Privacy -->
    <section class="settings-card">
      <h2>Privacy</h2>
      <label class="acct-check">
        <input type="checkbox" :checked="profile?.leaderboard_visible" :disabled="savingVisibility" @change="toggleVisibility" />
        <span>
          Show my username on public leaderboards.
          <span class="muted">When this is off, your runs still count but appear as "Private player" to others.</span>
        </span>
      </label>
      <p v-if="user?.is_child" class="acct-note spaced">
        This is a child's account, so it's hidden by default. Parents can turn this on if they're happy for the username to be public.
      </p>
      <p v-if="visibilityError" class="acct-error spaced">{{ visibilityError }}</p>
    </section>

    <!-- Email -->
    <section class="settings-card">
      <h2>Email</h2>
      <p class="row">
        <span>{{ user?.email }}</span>
        <span :class="['pill', user?.email_verified ? 'pill--ok' : 'pill--warn']">{{ user?.email_verified ? 'Confirmed' : 'Not confirmed' }}</span>
      </p>
      <template v-if="!user?.email_verified && authStore.emailEnabled">
        <p class="muted">Confirming your email lets you reset your password if you forget it.</p>
        <QmButton variant="outline" :loading="sendingVerify" @click="resendVerify">Send confirmation email</QmButton>
        <p v-if="verifyMsg" :class="verifyOk ? 'acct-success' : 'acct-error'" class="spaced">{{ verifyMsg }}</p>
      </template>
    </section>

    <!-- Password -->
    <section class="settings-card">
      <h2>{{ user?.has_password ? 'Change password' : 'Add a password' }}</h2>
      <p v-if="!user?.has_password" class="muted">You sign in with Google. Adding a password lets you sign in with your email too.</p>
      <form class="acct-form" @submit.prevent="savePassword">
        <QmInput v-if="user?.has_password" id="set-current" v-model="currentPassword" type="password" label="Current password" />
        <QmInput id="set-new" v-model="newPassword" type="password" label="New password" placeholder="Min 8 characters" :error="passwordError" />
        <p v-if="passwordMsg" :class="passwordOk ? 'acct-success' : 'acct-error'">{{ passwordMsg }}</p>
        <div><QmButton type="submit" variant="primary" :loading="savingPassword">Save password</QmButton></div>
      </form>
    </section>

    <!-- Delete -->
    <section class="settings-card settings-card--danger">
      <h2>Delete account</h2>
      <p class="muted">
        This permanently deletes your account, game history, badges and lesson progress. It can't be undone.
      </p>
      <QmButton v-if="!confirmingDelete" variant="outline" @click="confirmingDelete = true">Delete my account…</QmButton>
      <form v-else class="acct-form" @submit.prevent="deleteAccount">
        <QmInput
          v-if="user?.has_password"
          id="del-password"
          v-model="deletePassword"
          type="password"
          label="Enter your password to confirm"
        />
        <QmInput
          v-else
          id="del-username"
          v-model="deleteUsername"
          :label="`Type your username (${profile?.username}) to confirm`"
        />
        <p v-if="deleteError" class="acct-error">{{ deleteError }}</p>
        <div class="row">
          <QmButton type="submit" variant="primary" class="danger-btn" :loading="deleting">Delete forever</QmButton>
          <QmButton type="button" variant="ghost" @click="confirmingDelete = false">Cancel</QmButton>
        </div>
      </form>
    </section>
  </div>
</template>

<script setup>
import { reactive, ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import QmInput from '@/components/ui/QmInput.vue'
import QmButton from '@/components/ui/QmButton.vue'

const router = useRouter()
const authStore = useAuthStore()
const { user, profile } = storeToRefs(authStore)

// Profile
const displayName = ref('')
const username = ref('')
const profileErrors = reactive({ display_name: '', username: '' })
const profileMsg = ref('')
const profileOk = ref(false)
const savingProfile = ref(false)

watch(profile, (p) => {
  if (!p) return
  displayName.value = p.display_name || ''
  username.value = p.username || ''
}, { immediate: true })

async function saveProfile() {
  profileErrors.display_name = ''
  profileErrors.username = ''
  profileMsg.value = ''
  const name = displayName.value.trim()
  const handle = username.value.trim()
  if (!name) { profileErrors.display_name = 'Please enter a name'; return }
  if (!/^[A-Za-z0-9_.]{3,30}$/.test(handle)) { profileErrors.username = '3–30 characters: letters, numbers, _ or .'; return }

  savingProfile.value = true
  const { error } = await authStore.updateProfile({ display_name: name, username: handle })
  savingProfile.value = false
  profileOk.value = !error
  profileMsg.value = error ? error.message : 'Saved.'
}

// Privacy
const savingVisibility = ref(false)
const visibilityError = ref('')

async function toggleVisibility(event) {
  visibilityError.value = ''
  savingVisibility.value = true
  const { error } = await authStore.updateProfile({ leaderboard_visible: event.target.checked })
  savingVisibility.value = false
  if (error) {
    visibilityError.value = error.message
    event.target.checked = !event.target.checked
  }
}

// Email
const sendingVerify = ref(false)
const verifyMsg = ref('')
const verifyOk = ref(false)

async function resendVerify() {
  sendingVerify.value = true
  const { data, error } = await authStore.resendVerification()
  sendingVerify.value = false
  verifyOk.value = !error
  if (error) verifyMsg.value = error.message
  else if (data.already_verified) { verifyMsg.value = 'Your email is already confirmed.'; authStore.markEmailVerified() }
  else verifyMsg.value = `Sent! Check ${user.value.email} (and the spam folder).`
}

// Password
const currentPassword = ref('')
const newPassword = ref('')
const passwordError = ref('')
const passwordMsg = ref('')
const passwordOk = ref(false)
const savingPassword = ref(false)

async function savePassword() {
  passwordError.value = ''
  passwordMsg.value = ''
  if (newPassword.value.length < 8) { passwordError.value = 'Must be at least 8 characters'; return }

  savingPassword.value = true
  const { error } = await authStore.changePassword(currentPassword.value, newPassword.value)
  savingPassword.value = false
  passwordOk.value = !error
  if (error) { passwordMsg.value = error.message; return }
  passwordMsg.value = 'Password saved. You were signed out on your other devices.'
  currentPassword.value = ''
  newPassword.value = ''
}

// Delete
const confirmingDelete = ref(false)
const deletePassword = ref('')
const deleteUsername = ref('')
const deleteError = ref('')
const deleting = ref(false)

async function deleteAccount() {
  deleteError.value = ''
  deleting.value = true
  const { error } = await authStore.deleteAccount({
    password: deletePassword.value || null,
    confirmUsername: deleteUsername.value || null,
  })
  deleting.value = false
  if (error) { deleteError.value = error.message; return }
  router.replace({ path: '/', query: { deleted: '1' } })
}
</script>

<style scoped>
.settings-page {
  max-width: 640px;
  margin: 0 auto;
  padding: 2rem 1.5rem 4rem;
}

.settings-header { margin-bottom: 2rem; }

.settings-tag {
  font-size: 0.7rem;
  font-weight: 700;
  letter-spacing: 0.2em;
  color: var(--color-plasma);
  margin-bottom: 0.5rem;
}

.settings-header h1 { font-size: 1.75rem; margin-bottom: 0.4rem; }

.settings-card {
  background: var(--color-workshop);
  border: 1px solid var(--color-border-light);
  border-radius: 12px;
  padding: 1.5rem;
  margin-bottom: 1.25rem;
}

.settings-card h2 {
  font-size: 1.15rem;
  margin-bottom: 1rem;
}

.settings-card--danger { border-color: rgba(248, 113, 113, 0.4); }

.muted {
  display: block;
  color: var(--color-subtext);
  font-size: 0.88rem;
  line-height: 1.55;
  margin-bottom: 1rem;
}

.acct-check .muted { margin: 0.2rem 0 0; }

.spaced { margin-top: 1rem; }

.row {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  flex-wrap: wrap;
  margin-bottom: 0.75rem;
  word-break: break-all;
}

.pill {
  font-size: 0.72rem;
  font-weight: 700;
  padding: 0.2rem 0.6rem;
  border-radius: 999px;
}

.pill--ok { background: var(--color-plasma-soft); color: var(--color-plasma-dim); }
.pill--warn { background: rgba(251, 191, 36, 0.15); color: #92400e; }

.danger-btn { background: #dc2626 !important; border-color: #dc2626 !important; }
</style>
