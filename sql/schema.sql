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
