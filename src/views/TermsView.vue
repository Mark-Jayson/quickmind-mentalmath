<template>
  <LegalPage tag="TERMS" title="Terms of Use" updated="December 13, 2026">
    <div class="legal-summary">
      <strong>The short version:</strong> QuickMind is free to use for learning and fun. Play fair, pick a
      friendly username, and don't try to break the site.
    </div>

    <h2>Using QuickMind</h2>
    <p>
      QuickMind is a free website for learning and practising mental math. By creating an account or using the
      site, you agree to these terms and to our <router-link to="/privacy">Privacy Policy</router-link>.
    </p>

    <h2>Accounts</h2>
    <ul>
      <li>Give accurate information, including your birth year.</li>
      <li>Children under 13 need a parent or guardian to create their account. The parent is responsible for the account.</li>
      <li>Keep your password private. You're responsible for what happens on your account.</li>
      <li>One person per account.</li>
    </ul>

    <h2>Play fair</h2>
    <ul>
      <li>Don't use bots, scripts, calculators or other tools to answer Mathlympics questions or to change your results.</li>
      <li>Usernames and names must be friendly: nothing offensive, hateful, sexual, or pretending to be someone else (including QuickMind staff).</li>
      <li>Don't try to attack, overload or get unauthorised access to the site.</li>
    </ul>
    <p>
      We may remove results, change usernames, or suspend or delete accounts that break these rules, especially
      to keep the site safe for children.
    </p>

    <h2>Learning content</h2>
    <p>
      The techniques taught on QuickMind are inspired by the mental math methods popularised by Arthur Benjamin
      in <em>Secrets of Mental Math</em>. QuickMind is an independent project and isn't affiliated with or
      endorsed by Arthur Benjamin or his publishers. If you enjoy these methods, we recommend reading the book.
    </p>

    <h2>No guarantees</h2>
    <p>
      QuickMind is provided free and "as is". We work to keep it running and accurate, but we can't promise it
      will always be available or error-free, and we may change or stop features at any time. To the extent the
      law allows, we aren't liable for losses from using the site.
    </p>

    <h2>Ending your account</h2>
    <p>You can delete your account at any time in Settings.</p>

    <h2>Changes</h2>
    <p>
      We may update these terms. If we do, we'll change the date at the top of this page. Continuing to use the
      site means you accept the updated terms.
    </p>

    <p v-if="contact">Questions? Email <a :href="`mailto:${contact}`">{{ contact }}</a>.</p>
  </LegalPage>
</template>

<script setup>
import { storeToRefs } from 'pinia'
import LegalPage from '@/components/layout/LegalPage.vue'
import { useAuthStore } from '@/stores/auth'

const { contactEmail: contact } = storeToRefs(useAuthStore())
</script>
