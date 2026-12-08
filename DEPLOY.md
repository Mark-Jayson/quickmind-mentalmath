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
