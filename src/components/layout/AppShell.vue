<template>
  <div class="app-shell">
    <NavBar v-if="!isFullscreen" />
    <main :class="['app-content', { 'app-content--fullscreen': isFullscreen }]">
      <slot />
    </main>
    <SiteFooter v-if="!isFullscreen" />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import NavBar from './NavBar.vue'
import SiteFooter from './SiteFooter.vue'
import { useMathlympicsStore } from '@/stores/mathlympics'

const route = useRoute()
const mathStore = useMathlympicsStore()

// Focus mode: hide the navbar while a Mathlympics game is in progress so the
// game's own top bar (timer, progress, quit) is visible.
const isFullscreen = computed(() => {
  return route.name === 'Mathlympics' && mathStore.isPlaying
})
</script>

<style scoped>
.app-shell {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--color-workshop);
  /* Stray decorative elements (e.g. hidden badge tooltips) must not cause sideways scrolling on phones. */
  overflow-x: clip;
}

.app-content {
  flex: 1;
  padding-top: 64px;
}

.app-content--fullscreen {
  padding-top: 0;
}
</style>
