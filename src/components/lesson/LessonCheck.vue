<template>
  <div class="chk">
    <p class="chk-q">{{ question }}</p>
    <div class="chk-choices">
      <button
        v-for="(c, i) in choices"
        :key="i"
        type="button"
        :class="['chk-choice', {
          'chk-choice--right': solved && i === answer,
          'chk-choice--wrong': tried.includes(i),
        }]"
        :disabled="solved || tried.includes(i)"
        @click="choose(i)"
      >
        <span class="chk-letter">{{ 'ABCD'[i] }}</span>
        <span>{{ c }}</span>
        <CheckCircle v-if="solved && i === answer" :size="18" class="chk-mark" />
        <XCircle v-else-if="tried.includes(i)" :size="18" class="chk-mark" />
      </button>
    </div>
    <p v-if="solved" class="chk-explain chk-explain--right">
      <strong>{{ tried.length ? 'There you go.' : 'Yes!' }}</strong> {{ explain }}
    </p>
    <p v-else-if="tried.length" class="chk-explain chk-explain--wrong">Not that one. Have another think.</p>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { CheckCircle, XCircle } from 'lucide-vue-next'

const props = defineProps({
  question: { type: String, required: true },
  choices: { type: Array, required: true },
  answer: { type: Number, required: true },
  explain: { type: String, default: '' },
})
const emit = defineEmits(['done'])

const tried = ref([])
const solved = ref(false)

function choose(i) {
  if (i === props.answer) {
    solved.value = true
    emit('done')
  } else {
    tried.value.push(i)
  }
}
</script>

<style scoped>
.chk { display: flex; flex-direction: column; gap: 1rem; }

.chk-q { font-size: 1.05rem; font-weight: 600; color: var(--color-charcoal); line-height: 1.5; }

.chk-choices { display: flex; flex-direction: column; gap: 0.5rem; }

.chk-choice {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.8rem 1rem;
  border: 2px solid var(--color-border-light);
  border-radius: 12px;
  background: var(--color-workshop);
  font-size: 0.95rem;
  color: var(--color-charcoal);
  text-align: left;
  cursor: pointer;
  transition: border-color 0.2s, background 0.2s;
}

.chk-choice:hover:not(:disabled) { border-color: var(--color-plasma); }

.chk-letter {
  flex-shrink: 0;
  width: 1.6rem;
  height: 1.6rem;
  display: grid;
  place-items: center;
  border-radius: 50%;
  background: var(--color-workshop-alt);
  font-size: 0.75rem;
  font-weight: 700;
  color: var(--color-subtext);
}

.chk-mark { margin-left: auto; flex-shrink: 0; }

.chk-choice--right { border-color: var(--color-success); background: #ecfdf5; }
.chk-choice--right .chk-mark { color: #059669; }
.chk-choice--wrong { border-color: #fecaca; background: #fef2f2; color: var(--color-subtext); cursor: default; }
.chk-choice--wrong .chk-mark { color: var(--color-error); }
.chk-choice:disabled:not(.chk-choice--wrong):not(.chk-choice--right) { opacity: 0.6; cursor: default; }

.chk-explain { font-size: 0.9rem; line-height: 1.6; padding: 0.75rem 1rem; border-radius: 10px; }
.chk-explain--right { background: var(--color-plasma-soft); color: var(--color-charcoal); }
.chk-explain--wrong { color: #b91c1c; }
</style>
