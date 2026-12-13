-- ==========================================
-- Quickmind Seed Data: Badges & Lessons
-- ==========================================
-- Idempotent: re-running updates the catalog in place.

-- Lesson Badges (50 XP each)
INSERT INTO public.badges (id, name, description, icon, category, xp_reward) VALUES
  ('lesson_left_to_right_addition', 'Left-to-Right Adder', 'Completed the Left-to-Right Addition lesson', 'Plus', 'lesson', 50),
  ('lesson_complement_addition', 'Complement Master', 'Completed the Complements & Carries lesson', 'Layers', 'lesson', 50),
  ('lesson_2by1_multiplication', 'Two-by-One Pro', 'Completed the 2×1 Multiplication lesson', 'Grid3X3', 'lesson', 50),
  ('lesson_3by1_multiplication', 'Triple Threat', 'Completed the 3×1 Multiplication lesson', 'Calculator', 'lesson', 50),
  ('lesson_squaring_numbers', 'Square Dealer', 'Completed the Squaring Numbers lesson', 'Square', 'lesson', 50),
  ('lesson_2by2_criss_cross', 'Criss-Cross Champion', 'Completed the 2×2 Criss-Cross lesson', 'Hash', 'lesson', 50),
  ('lesson_phonetic_code', 'Memory Encoder', 'Completed the Phonetic Code lesson', 'Brain', 'lesson', 50),
  ('lesson_mental_workspace', 'Mental Architect', 'Completed the Mental Workspace lesson', 'Cpu', 'lesson', 50),
  ('lesson_day_of_week', 'Time Traveler', 'Completed the Day of the Week lesson', 'Calendar', 'lesson', 50),
  ('lesson_multiples_11', 'Eleven Master', 'Completed the Multiply by 11 lesson', 'Zap', 'lesson', 50)
ON CONFLICT (id) DO UPDATE SET
  name = EXCLUDED.name,
  description = EXCLUDED.description,
  icon = EXCLUDED.icon,
  category = EXCLUDED.category,
  xp_reward = EXCLUDED.xp_reward;

-- Mathlympics Milestone Badges
INSERT INTO public.badges (id, name, description, icon, category, xp_reward) VALUES
  ('mathlympics_first_session', 'First Steps', 'Completed your first Mathlympics session', 'Flag', 'mathlympics', 10),
  ('mathlympics_2x1_perfect', 'Perfect 2×1', 'Scored 100% on a 2×1 set', 'Star', 'mathlympics', 10),
  ('mathlympics_3x1_perfect', 'Perfect 3×1', 'Scored 100% on a 3×1 set', 'Star', 'mathlympics', 10),
  ('mathlympics_2x2_perfect', 'Perfect 2×2', 'Scored 100% on a 2×2 set', 'Star', 'mathlympics', 10),
  ('mathlympics_squaring_perfect', 'Perfect Squarer', 'Scored 100% on a Squaring set', 'Star', 'mathlympics', 10),
  ('mathlympics_speed_demon', 'Speed Demon', 'Averaged under 5 seconds per question', 'Zap', 'mathlympics', 50),
  ('mathlympics_40_set', 'Marathon Mind', 'Completed a 40-question set', 'Target', 'mathlympics', 50)
ON CONFLICT (id) DO UPDATE SET
  name = EXCLUDED.name,
  description = EXCLUDED.description,
  icon = EXCLUDED.icon,
  category = EXCLUDED.category,
  xp_reward = EXCLUDED.xp_reward;

-- Competitive Top 3 Badges (200 XP each)
INSERT INTO public.badges (id, name, description, icon, category, xp_reward) VALUES
  ('medal_gold', 'Gold Medal', 'Reached #1 on a category leaderboard', 'Trophy', 'milestone', 200),
  ('medal_silver', 'Silver Medal', 'Reached #2 on a category leaderboard', 'Award', 'milestone', 200),
  ('medal_bronze', 'Bronze Medal', 'Reached #3 on a category leaderboard', 'Medal', 'milestone', 200)
ON CONFLICT (id) DO UPDATE SET
  name = EXCLUDED.name,
  description = EXCLUDED.description,
  icon = EXCLUDED.icon,
  category = EXCLUDED.category,
  xp_reward = EXCLUDED.xp_reward;

-- General Milestone Badges
INSERT INTO public.badges (id, name, description, icon, category, xp_reward) VALUES
  ('milestone_all_lessons', 'Scholar', 'Completed all curriculum lessons', 'GraduationCap', 'milestone', 500),
  ('milestone_100_sessions', 'Centurion', 'Completed 100 Mathlympics sessions', 'Award', 'milestone', 500)
ON CONFLICT (id) DO UPDATE SET
  name = EXCLUDED.name,
  description = EXCLUDED.description,
  icon = EXCLUDED.icon,
  category = EXCLUDED.category,
  xp_reward = EXCLUDED.xp_reward;

-- Lessons
INSERT INTO public.lessons (id, title, description, category, sort_order, badge_id, content) VALUES
  ('left_to_right_addition', 'Left-to-Right Addition', 'Add the big parts first, the way mental math experts do.', 'addition', 1, 'lesson_left_to_right_addition', '{"steps": 3}'::jsonb),
  ('complement_addition', 'Complements: Make It Round', 'Use friends of 10 and 100 to add and subtract without carrying.', 'addition', 2, 'lesson_complement_addition', '{"steps": 2}'::jsonb),
  ('2by1_multiplication', '2-Digit × 1-Digit', 'Split the number, multiply the big part first, then add.', 'multiplication', 3, 'lesson_2by1_multiplication', '{"steps": 2}'::jsonb),
  ('3by1_multiplication', '3-Digit × 1-Digit', 'The same idea with one more part. Add as you go.', 'multiplication', 4, 'lesson_3by1_multiplication', '{"steps": 1}'::jsonb),
  ('squaring_numbers', 'Squaring Numbers', 'Two tricks that make squaring any two-digit number quick.', 'multiplication', 5, 'lesson_squaring_numbers', '{"steps": 2}'::jsonb),
  ('2by2_criss_cross', '2-Digit × 2-Digit (Criss-Cross)', 'Four small multiplications, combined left to right.', 'multiplication', 6, 'lesson_2by2_criss_cross', '{"steps": 1}'::jsonb),
  ('phonetic_code', 'The Phonetic Code', 'Turn numbers into words, because words are easier to remember.', 'memory', 7, 'lesson_phonetic_code', '{"steps": 1}'::jsonb),
  ('mental_workspace', 'Holding Numbers in Your Head', 'How to keep track of the middle of a long calculation.', 'memory', 8, 'lesson_mental_workspace', '{"steps": 1}'::jsonb),
  ('day_of_week', 'Day of the Week', 'Find the weekday of any date from 1900 to 2099.', 'calendar', 9, 'lesson_day_of_week', '{"steps": 1}'::jsonb),
  ('multiples_11', 'Multiply by 11', 'Split the digits and put their sum in the middle.', 'multiplication', 10, 'lesson_multiples_11', '{"steps": 1}'::jsonb)
ON CONFLICT (id) DO UPDATE SET
  title = EXCLUDED.title,
  description = EXCLUDED.description,
  category = EXCLUDED.category,
  sort_order = EXCLUDED.sort_order,
  badge_id = EXCLUDED.badge_id,
  content = EXCLUDED.content;
