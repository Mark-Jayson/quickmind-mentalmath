<template>
  <div class="google-signin">
    <div ref="buttonEl" class="google-signin-btn" />
    <p v-if="loadError" class="google-signin-error">{{ loadError }}</p>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'

const props = defineProps({
  clientId: { type: String, required: true },
  // 'signin_with' | 'signup_with' | 'continue_with'
  text: { type: String, default: 'signin_with' },
})

const emit = defineEmits(['credential'])

const buttonEl = ref(null)
const loadError = ref('')

let gisScriptPromise = null

function loadGoogleScript() {
  if (window.google?.accounts?.id) return Promise.resolve()
  if (!gisScriptPromise) {
    gisScriptPromise = new Promise((resolve, reject) => {
      const script = document.createElement('script')
      script.src = 'https://accounts.google.com/gsi/client'
      script.async = true
      script.defer = true
      script.onload = () => resolve()
      script.onerror = () => {
        gisScriptPromise = null
        reject(new Error('Could not load Google Sign-In'))
      }
      document.head.appendChild(script)
    })
  }
  return gisScriptPromise
}

onMounted(async () => {
  try {
    await loadGoogleScript()
    if (!buttonEl.value) return

    window.google.accounts.id.initialize({
      client_id: props.clientId,
      callback: (response) => {
        if (response?.credential) emit('credential', response.credential)
      },
      ux_mode: 'popup',
    })

    const width = Math.min(400, Math.max(200, buttonEl.value.offsetWidth || 340))
    window.google.accounts.id.renderButton(buttonEl.value, {
      type: 'standard',
      theme: 'outline',
      size: 'large',
      shape: 'rectangular',
      text: props.text,
      logo_alignment: 'center',
      width,
    })
  } catch (err) {
    loadError.value = err.message
  }
})
</script>

<style scoped>
.google-signin {
  width: 100%;
}

.google-signin-btn {
  width: 100%;
  min-height: 44px;
  display: flex;
  justify-content: center;
}

.google-signin-error {
  margin-top: 0.5rem;
  font-size: 0.75rem;
  color: var(--color-error, #c0392b);
  text-align: center;
}
</style>
