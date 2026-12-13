<template>
  <LegalPage tag="PRIVACY" title="Privacy Policy" updated="December 13, 2026">
    <div class="legal-summary">
      <strong>The short version:</strong> we collect only what's needed to run QuickMind. We don't show ads,
      sell data, or use tracking cookies. Only your username can appear publicly, and children's accounts
      are hidden from leaderboards by default. You can delete your account at any time in Settings.
    </div>

    <h2>Who we are</h2>
    <p>
      QuickMind is a free website for learning and practising mental math.
      <template v-if="contact">
        Questions about privacy? Email <a :href="`mailto:${contact}`">{{ contact }}</a>.
      </template>
    </p>

    <h2>What we collect</h2>
    <ul>
      <li><strong>Account details:</strong> your email address, a username, the name you enter, and your birth year. Your password is stored only as a secure one-way hash, never as plain text.</li>
      <li><strong>If you sign in with Google:</strong> your name, email address and Google account ID. We don't store your Google profile photo.</li>
      <li><strong>Your activity:</strong> Mathlympics results (each question, your answer and how long it took), lesson progress, badges and XP.</li>
      <li><strong>Technical data:</strong> like any website, our hosting provider sees IP addresses and keeps short-term server logs, which we use only to keep the site running and secure (for example, to stop repeated password guessing).</li>
    </ul>
    <p>
      To keep you signed in, your browser stores a sign-in token in local storage. We don't use cookies,
      advertising, or analytics trackers.
    </p>

    <h2>How we use it</h2>
    <ul>
      <li>To run your account, save your progress and show your results.</li>
      <li>To rank players on the leaderboards.</li>
      <li>To send emails you need, such as confirming your address or resetting your password. We don't send marketing emails.</li>
      <li>To protect the site from abuse and cheating.</li>
    </ul>
    <p>We never sell your information or share it with advertisers.</p>

    <h2>What other people can see</h2>
    <p>
      If your leaderboard visibility is on, other visitors can see your <strong>username</strong> and your best
      results. Your name, email address and birth year are never shown publicly. You can hide yourself from
      leaderboards in Settings; your results then appear as "Private player".
    </p>

    <h2>Children</h2>
    <p>
      QuickMind is designed for learners of all ages. Children under 13 can only get an account if a parent or
      guardian creates it, using the parent's own email address and agreeing to this policy. For children's
      accounts we:
    </p>
    <ul>
      <li>collect only what's needed to run the account (a nickname-style username, a first name, the birth year, and practice results);</li>
      <li>hide the account from public leaderboards unless a parent turns it on;</li>
      <li>send account emails to the parent, not the child.</li>
    </ul>
    <p>
      Parents can review, change or delete their child's information at any time in Settings<template v-if="contact">, or by emailing <a :href="`mailto:${contact}`">{{ contact }}</a></template>.
      If we learn that a child under 13 has an account without a parent's consent, we will delete it.
    </p>

    <h2>Services we use</h2>
    <p>We use a few trusted providers to run the site. They process data only on our behalf:</p>
    <ul>
      <li><strong>Railway</strong>: hosting the website and server.</li>
      <li><strong>Neon</strong>: storing the database.</li>
      <li><strong>Google</strong>: only if you choose "Sign in with Google".</li>
      <li><strong>An email delivery service</strong>: to send account emails.</li>
    </ul>

    <h2>How long we keep it</h2>
    <p>
      We keep your information while your account exists. When you delete your account, your account details,
      game history, badges and lesson progress are deleted straight away. Unfinished games are removed after a
      day, and links in emails expire (password reset links after 1 hour).
    </p>

    <h2>Your choices and rights</h2>
    <ul>
      <li><strong>See and correct</strong> your details in Settings.</li>
      <li><strong>Hide</strong> yourself from leaderboards in Settings.</li>
      <li><strong>Delete</strong> your account and data in Settings.</li>
      <li v-if="contact"><strong>Ask us</strong> anything about your data at <a :href="`mailto:${contact}`">{{ contact }}</a>.</li>
    </ul>

    <h2>Security</h2>
    <p>
      The site uses HTTPS, passwords are hashed with bcrypt, and sign-in attempts are rate-limited. No system is
      perfectly secure, so please use a password you don't use anywhere else.
    </p>

    <h2>Changes</h2>
    <p>If we change this policy, we'll update the date at the top of this page.</p>
  </LegalPage>
</template>

<script setup>
import { storeToRefs } from 'pinia'
import LegalPage from '@/components/layout/LegalPage.vue'
import { useAuthStore } from '@/stores/auth'

const { contactEmail: contact } = storeToRefs(useAuthStore())
</script>
