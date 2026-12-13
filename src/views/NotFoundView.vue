<template>
  <div class="not-found">
    <p class="nf-code">404</p>
    <h1>Page not found</h1>
    <p class="nf-desc">The page you're looking for doesn't exist or has moved.</p>
    <div class="nf-actions">
      <router-link :to="authStore.isAuthenticated ? '/dashboard' : '/'">
        <QmButton variant="primary">{{ authStore.isAuthenticated ? 'Go to Dashboard' : 'Go Home' }}</QmButton>
      </router-link>
      <router-link to="/leaderboard">
        <QmButton variant="outline">View Leaderboard</QmButton>
      </router-link>
    </div>
  </div>
</template>

<script setup>
import QmButton from '@/components/ui/QmButton.vue'
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()
</script>

<style scoped>
.not-found {
  max-width: 560px;
  margin: 0 auto;
  padding: 6rem 1.5rem;
  text-align: center;
}

.nf-code {
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.2em;
  color: var(--color-plasma);
  margin-bottom: 0.75rem;
}

.not-found h1 {
  font-size: 2rem;
  margin-bottom: 0.5rem;
}

.nf-desc {
  color: var(--color-subtext);
  margin-bottom: 2rem;
}

.nf-actions {
  display: flex;
  gap: 0.75rem;
  justify-content: center;
  flex-wrap: wrap;
}
</style>
