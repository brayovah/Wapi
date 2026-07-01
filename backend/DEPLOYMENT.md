# Deploy Wapi to Render + Neon PostgreSQL

## Prerequisites

- GitHub repository containing the `backend/` folder (or repo root = `backend/`)
- [Neon](https://neon.tech) account (free tier)
- [Render](https://render.com) account (free tier)

## 1. Create the database (Neon)

1. Sign in to Neon and create a project.
2. Copy the **connection string** (pooled or direct). It should look like:
   ```
   postgresql://user:password@ep-xxx.region.aws.neon.tech/neondb?sslmode=require
   ```
3. Keep this string secret — you will paste it into Render as `DATABASE_URL`.

## 2. Push code to GitHub

Ensure `venv/`, `.env`, and `__pycache__/` are **not** committed (see `.gitignore`).

## 3. Create the web service (Render)

1. **New → Web Service** → connect your GitHub repo.
2. **Root directory**: `backend` (if the repo contains the parent folder; otherwise leave blank).
3. **Runtime**: Python 3
4. **Build command**:
   ```
   pip install -r requirements.txt
   ```
5. **Start command** (or use Procfile):
   ```
   gunicorn run:app --bind 0.0.0.0:$PORT
   ```
6. **Release command** (runs before each deploy — creates tables):
   ```
   python init_db.py
   ```

## 4. Environment variables (Render dashboard)

| Variable | Value |
|----------|--------|
| `DATABASE_URL` | Neon connection string (include `?sslmode=require`) |
| `SECRET_KEY` | Long random string (e.g. `openssl rand -hex 32`) |
| `FLASK_DEBUG` | `0` |

Render sets `PORT` automatically — do not override it.

Python **3.11.11** is pinned via `.python-version` in the service root (Render ignores Heroku-style `runtime.txt`). Optional fallback: set `PYTHON_VERSION` to `3.11.11` in the Render dashboard.

## 5. Deploy

1. Click **Deploy** (or push to the connected branch).
2. Wait for build → release (`init_db.py`) → web service start.
3. Open your Render URL (e.g. `https://wapi-xxxx.onrender.com`).

## 6. Smoke test

| Step | URL / action |
|------|----------------|
| Health | `GET /health` → `{"status":"ok"}` |
| Home | `/` loads search page |
| Sign up | `/register` → create farmer or vet account |
| Login | `/login` |
| Search | Post an address on home → results page |
| Appointments | `/appointments` (after login) |

## Troubleshooting

| Problem | Fix |
|---------|-----|
| Build uses Python 3.14 | Ensure `.python-version` (`3.11.11`) is in the Render root directory (`backend/`) |
| Build fails on `pip install` | Python 3.11 is pinned via `.python-version`; check `requirements.txt` |
| `DATABASE_URL environment variable is required` | Add `DATABASE_URL` in Render env vars |
| `SECRET_KEY ... required` | Set `SECRET_KEY` and `FLASK_DEBUG=0` |
| `relation "users" does not exist` | Ensure **Release command** is `python init_db.py` |
| DB connection / SSL errors | Use Neon string with `?sslmode=require` |
| Login cookie not sticking | Confirm `FLASK_DEBUG=0` (secure cookies on HTTPS) |

## Local development (unchanged)

```powershell
copy .env.example .env
# Edit .env with local Postgres URL and FLASK_DEBUG=1
pip install -r requirements.txt
python init_db.py
$env:FLASK_APP="run.py"
flask run
```
