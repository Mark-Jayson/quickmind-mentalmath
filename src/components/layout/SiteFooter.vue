<template>
  <footer class="site-footer">
    <div class="footer-inner">
      <p class="footer-note">
        QuickMind teaches mental math methods popularised by Arthur Benjamin. It's an independent project, not affiliated with him.
      </p>
      <nav class="footer-links" aria-label="Footer">
        <router-link to="/privacy">Privacy</router-link>
        <router-link to="/terms">Terms</router-link>
        <a v-if="contact" :href="`mailto:${contact}`">Contact</a>
      </nav>
    </div>
  </footer>
</template>

<script setup>
import { storeToRefs } from 'pinia'
import { useAuthStore } from '@/stores/auth'

const { contactEmail: contact } = storeToRefs(useAuthStore())
</script>

<style scoped>
.site-footer {
  border-top: 1px solid var(--color-border-light);
  background: var(--color-workshop);
  padding: 1.5rem;
}

.footer-inner {
  max-width: 1200px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem 2rem;
  flex-wrap: wrap;
}

.footer-note {
  color: var(--color-subtext);
  font-size: 0.82rem;
  line-height: 1.5;
  max-width: 560px;
}

.footer-links {
  display: flex;
  gap: 1.25rem;
}

.footer-links a {
  color: var(--color-charcoal);
  font-size: 0.88rem;
  font-weight: 600;
  text-decoration: none;
}

.footer-links a:hover { color: var(--color-plasma); }
</style>
