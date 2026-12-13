<template>
  <article class="legal-page">
    <p class="legal-tag">{{ tag }}</p>
    <h1>{{ title }}</h1>
    <p class="legal-updated">Last updated {{ updated }}</p>
    <hr class="plasma-line" />
    <slot />
  </article>
</template>

<script setup>
defineProps({
  tag: { type: String, required: true },
  title: { type: String, required: true },
  updated: { type: String, required: true },
})
</script>

<style scoped>
.legal-page {
  max-width: 720px;
  margin: 0 auto;
  padding: 2.5rem 1.5rem 5rem;
  font-size: 1rem;
  line-height: 1.7;
  color: var(--color-charcoal);
}

.legal-tag {
  font-size: 0.7rem;
  font-weight: 700;
  letter-spacing: 0.2em;
  color: var(--color-plasma);
  margin-bottom: 0.5rem;
}

h1 { font-size: 2rem; margin-bottom: 0.25rem; }

.legal-updated { color: var(--color-subtext); font-size: 0.88rem; margin-bottom: 1rem; }

:slotted(h2) {
  font-size: 1.25rem;
  margin: 2.25rem 0 0.75rem;
}

:slotted(p),
:slotted(ul) { margin-bottom: 1rem; }

:slotted(ul) { padding-left: 1.25rem; }

:slotted(li) { margin-bottom: 0.4rem; }

:slotted(a) { color: var(--color-plasma-dim); }

:slotted(.legal-summary) {
  background: var(--color-plasma-soft);
  border-radius: 10px;
  padding: 1rem 1.25rem;
  margin: 1.5rem 0;
}
</style>
