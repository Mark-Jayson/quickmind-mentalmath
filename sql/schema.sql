-- ==========================================
-- Quickmind Database Schema (PostgreSQL / Neon)
-- Idempotent: safe to run on every deploy (python -m api.init_db)
-- ==========================================

-- USERS (authentication; replaces Supabase auth.users)
CREATE TABLE IF NOT EXISTS public.users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  email TEXT NOT NULL,
  password_hash TEXT,            -- NULL for Google-only accounts
  google_sub TEXT UNIQUE,        -- Google account id, when linked
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX IF NOT EXISTS users_email_lower_key ON public.users (lower(email));

-- PROFILES (public user info, 1:1 with users)
CREATE TABLE IF NOT EXISTS public.profiles (
  id UUID PRIMARY KEY REFERENCES public.users(id) ON DELETE CASCADE,
  username TEXT UNIQUE NOT NULL,
  display_name TEXT,
  avatar_url TEXT,
  xp INTEGER NOT NULL DEFAULT 0,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX IF NOT EXISTS profiles_username_lower_key ON public.profiles (lower(username));

-- BADGES (static catalog)
CREATE TABLE IF NOT EXISTS public.badges (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  description TEXT,
  icon TEXT NOT NULL,
  category TEXT NOT NULL CHECK (category IN ('lesson', 'mathlympics', 'milestone')),
  xp_reward INTEGER NOT NULL DEFAULT 0
);

-- USER_BADGES (many-to-many junction)
CREATE TABLE IF NOT EXISTS public.user_badges (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  badge_id TEXT NOT NULL REFERENCES public.badges(id),
  earned_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  metadata JSONB
);

-- A badge is earned once per user, or once per distinct metadata
-- (e.g. a gold medal per category). Lets the API award atomically.
CREATE UNIQUE INDEX IF NOT EXISTS user_badges_unique_award
  ON public.user_badges (user_id, badge_id, COALESCE(metadata, '{}'::jsonb));

-- LESSONS (static curriculum catalog)
CREATE TABLE IF NOT EXISTS public.lessons (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  description TEXT,
  category TEXT NOT NULL,
  sort_order INTEGER NOT NULL,
  badge_id TEXT REFERENCES public.badges(id),
  content JSONB NOT NULL
);

-- USER_LESSON_PROGRESS
CREATE TABLE IF NOT EXISTS public.user_lesson_progress (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  lesson_id TEXT NOT NULL REFERENCES public.lessons(id),
  completed BOOLEAN NOT NULL DEFAULT false,
  quiz_score INTEGER,
  completed_at TIMESTAMPTZ,
  UNIQUE (user_id, lesson_id)
);

-- MATHLYMPICS_SESSIONS
CREATE TABLE IF NOT EXISTS public.mathlympics_sessions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  category TEXT NOT NULL CHECK (category IN ('2x1', '3x1', '2x2', 'squaring', 'multiples_11', 'day_of_week')),
  set_size INTEGER NOT NULL CHECK (set_size IN (10, 20, 40)),
  score INTEGER NOT NULL,
  accuracy REAL NOT NULL,
  total_time_ms INTEGER NOT NULL,
  avg_time_ms INTEGER NOT NULL,
  detail JSONB,
  played_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Leaderboard and history lookups
CREATE INDEX IF NOT EXISTS idx_sessions_leaderboard
  ON public.mathlympics_sessions (category, set_size, accuracy DESC, total_time_ms ASC);

-- Leaderboard ranks each player's best run (DISTINCT ON user_id).
CREATE INDEX IF NOT EXISTS idx_sessions_best_per_player
  ON public.mathlympics_sessions (category, set_size, user_id, accuracy DESC, total_time_ms ASC, played_at ASC);

CREATE INDEX IF NOT EXISTS idx_sessions_user_played
  ON public.mathlympics_sessions (user_id, played_at DESC);

-- ==========================================
-- Launch hardening (added after the first deploy; all idempotent)
-- ==========================================

-- Email verification, kids' accounts, and invalidating old sessions.
ALTER TABLE public.users ADD COLUMN IF NOT EXISTS email_verified BOOLEAN NOT NULL DEFAULT false;
ALTER TABLE public.users ADD COLUMN IF NOT EXISTS birth_year SMALLINT;            -- NULL = not asked (treated as 13+)
ALTER TABLE public.users ADD COLUMN IF NOT EXISTS parental_consent_at TIMESTAMPTZ; -- set when a parent creates a child's account
ALTER TABLE public.users ADD COLUMN IF NOT EXISTS token_version INTEGER NOT NULL DEFAULT 0; -- bump to sign out everywhere

-- Google already verified these addresses.
UPDATE public.users SET email_verified = true WHERE google_sub IS NOT NULL AND NOT email_verified;

-- Whether the player's username appears on public leaderboards.
ALTER TABLE public.profiles ADD COLUMN IF NOT EXISTS leaderboard_visible BOOLEAN NOT NULL DEFAULT true;

-- One-time links sent by email (password reset, email verification).
-- Only a SHA-256 hash of the token is stored.
CREATE TABLE IF NOT EXISTS public.auth_tokens (
  token_hash TEXT PRIMARY KEY,
  user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
  purpose TEXT NOT NULL CHECK (purpose IN ('reset_password', 'verify_email')),
  expires_at TIMESTAMPTZ NOT NULL,
  used_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_auth_tokens_user ON public.auth_tokens (user_id, purpose);

-- Mathlympics games in progress. The server creates the questions and keeps
-- the answers here, so results are marked server-side.
CREATE TABLE IF NOT EXISTS public.mathlympics_games (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
  category TEXT NOT NULL,
  set_size INTEGER NOT NULL,
  questions JSONB NOT NULL,
  started_at TIMESTAMPTZ NOT NULL DEFAULT now()   -- the row is deleted when the game is submitted
);

CREATE INDEX IF NOT EXISTS idx_games_started ON public.mathlympics_games (started_at);
