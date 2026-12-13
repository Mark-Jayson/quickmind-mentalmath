# Deploying Quickmind (Railway + Neon)

Quickmind runs as **one Railway service**: a FastAPI backend that also serves the
built Vue frontend. Data lives in a **Neon** Postgres database. Auth (email/password,
plus optional Google sign-in) is handled by the API with signed JWT sessions.

```
Browser ──► Railway service (Docker)
              ├─ /api/*  → FastAPI (api/)
              └─ /*      → built Vue app (dist/)
                     │
                     ▼
              Neon Postgres (DATABASE_URL)
```

## 1. Create the Neon database

1. In the [Neon console](https://console.neon.tech), create a project (pick a region close to your Railway region).
2. Click **Connect**, keep **Connection pooling** enabled, and copy the connection string. It looks like:
   `postgresql://USER:PASSWORD@ep-xxxx-pooler.REGION.aws.neon.tech/neondb?sslmode=require&channel_binding=require`

You don't need to run any SQL by hand. The app creates its tables and loads the badge/lesson
catalog itself every time it starts (see step 3).

## 2. Create the Railway service

1. Push this repo to GitHub.
2. In [Railway](https://railway.com), choose **New Project → Deploy from GitHub repo** and pick this repo.
   Railway reads `railway.json` and builds with the `Dockerfile`.
3. Open the service → **Variables** and add:

   | Variable | Value |
   |---|---|
   | `DATABASE_URL` | The Neon connection string from step 1 |
   | `JWT_SECRET` | A long random string. Generate one with `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
   | `GOOGLE_CLIENT_ID` | *(optional)* Enables "Sign in with Google" (see step 4) |
   | `JWT_EXPIRES_DAYS` | *(optional)* Login lifetime in days, default `7` |
   | `CONTACT_EMAIL` | *(recommended)* Shown on the Privacy, Terms and footer, and in parent emails |
   | `RESEND_API_KEY` or `BREVO_API_KEY`, plus `MAIL_FROM` | *(recommended)* Turns on password reset and email confirmation (see step 5) |
   | `APP_URL` | *(optional)* Public address used in email links. Defaults to Railway's domain |

4. **Settings → Networking → Generate Domain** to get a public URL.

## 3. What happens on each deploy

- **Build:** the Dockerfile builds the Vue app (`npm run build`) and installs the Python deps.
- **Start:** `uvicorn api.index:app` listens on Railway's `$PORT`. On startup it applies
  `sql/schema.sql` and `sql/seed.sql`. Both are idempotent, so this is safe on every restart.
  If the database can't be reached, the service fails to start and the **Deploy Logs**
  say why, instead of the site loading with broken signups.
- **Health check:** Railway waits for `GET /api/health` to return 200 before switching traffic.
  If your service ignores `railway.json` (Railway has deprecated it for new services), you can
  set this under **Settings → Deploy → Healthcheck Path**. It's optional.

### Troubleshooting

Open the service → **Deployments** → latest deployment → **Deploy Logs**.

| Symptom | Fix |
|---|---|
| `Could not connect to / set up the database` | `DATABASE_URL` is wrong. Paste just the `postgresql://...` string from Neon → Connect, not the `psql ...` command. |
| `JWT_SECRET is not set` | Add the `JWT_SECRET` variable. |
| Site shows "Can't reach the database right now" | Neon is unreachable or the project is suspended. Check the Neon console. |

## 4. (Optional) Google sign-in

1. In [Google Cloud Console](https://console.cloud.google.com/apis/credentials), create an
   **OAuth client ID** of type **Web application**.
2. Under **Authorized JavaScript origins**, add your Railway URL (e.g. `https://quickmind-production.up.railway.app`)
   and `http://localhost:5173` / `http://localhost:8000` for local testing.
3. Set `GOOGLE_CLIENT_ID` on Railway and redeploy. The Google button appears automatically
   on the Sign In / Sign Up pages. When the variable isn't set, the button is hidden.

A Google sign-in whose email matches an existing email/password account is linked to that account.
(If that account never confirmed its email, the Google owner takes it over and the old password stops working.)

Use `https://YOUR-DOMAIN/privacy` and `https://YOUR-DOMAIN/terms` as the privacy policy and
terms links on Google's OAuth consent screen.

## 5. (Recommended) Email: password reset and confirmation

Without an email provider, "Forgot your password?" is hidden and nobody can recover a lost
password. Railway blocks outgoing SMTP on most plans, so the app sends mail over HTTPS using
one of these (both have free tiers):

- **Resend** (resend.com): needs a domain you own (add its DNS records in Resend). Set
  `RESEND_API_KEY` and `MAIL_FROM`, e.g. `QuickMind <hello@yourdomain.com>`.
- **Brevo** (brevo.com): can send from a single verified address if you don't have a domain
  yet. Set `BREVO_API_KEY` and `MAIL_FROM` to that verified address.

Emails are only sent for password resets and email confirmation. Links use `APP_URL`, or
`https://$RAILWAY_PUBLIC_DOMAIN` when that isn't set (never the visitor's Host header).

## Safety features (for a public launch)

- **Mathlympics results are checked on the server.** The server creates the questions and keeps
  the answers; the browser only sends answers and timings. Recorded times can't be shorter than
  the real time the server saw (minus 2 s for network delay) or faster than 0.4 s per question.
  Someone writing a bot that genuinely solves questions could still post fast times, so keep an
  eye on the top of the boards.
- **Kids:** sign-up asks for a birth year. Anyone who might be under 13 needs a parent to create
  the account with the parent's email and consent. Kids' accounts are hidden from public
  leaderboards by default. Leaderboards only ever show usernames.
- **Names:** usernames and names are checked against a word list (`api/_lib/names.py`; add words there).
- **Rate limits:** sign-in, sign-up, password reset and game starts are rate-limited in memory.
  That's fine for one Railway instance; if you scale to several replicas, move it to Postgres/Redis.

---

## Local development

Requirements: Node 20+ and Python 3.11+.

```bash
# 1. Install dependencies
npm install
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt

# 2. Configure: copy .env.example to .env, then fill in DATABASE_URL and JWT_SECRET.
#    Tip: create a separate Neon *branch* for development so you don't touch production data.

# 3. Run the API (terminal 1). It creates the tables + seed data on startup.
uvicorn api.index:app --reload --port 8000

# 4. Run the frontend with hot reload (terminal 2). Vite proxies /api to port 8000.
npm run dev
```

To try the production setup locally, run `npm run build` and then open `http://localhost:8000`.
FastAPI serves the built `dist/` folder itself.

Interactive API docs are at `/api/docs`.

## Tests

The tests run the real API against a real Postgres database. **Use a throwaway database,
because the tests truncate all user data.** A Neon branch works well:

```bash
# PowerShell: $env:TEST_DATABASE_URL="postgresql://..."
TEST_DATABASE_URL="postgresql://...your-test-branch..." pytest
```

Without `TEST_DATABASE_URL` the tests are skipped.

## Notes

- Users and progress from the old Supabase project are **not** migrated. Everyone signs up fresh.
- Mathlympics scores are computed in the browser and trusted by the API, so a determined user
  could submit fake scores to the leaderboard.
