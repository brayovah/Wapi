# Wapi (Where To)

Minimal app connecting **livestock farmers** and **veterinary professionals**: search vets, sign up, login, submit service requests, and vets confirm/decline requests.

## Requirements

- Python 3.8+
- PostgreSQL 12+ (local or Docker)

## 1) Start PostgreSQL

### Option A — Docker (recommended)

```powershell
docker run --name wapi-postgres -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=wapi -p 5432:5432 -d postgres:15
```

### Option B — Local PostgreSQL

Create a database named `wapi` and note your username/password.

## 2) Configure environment

In the `backend` folder:

```powershell
copy .env.example .env
```

Edit `.env` if needed (default works with Docker command above):

```
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/wapi
SECRET_KEY=your-random-secret-key
FLASK_DEBUG=1
```

## 3) Install Python dependencies

```powershell
cd backend
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

## 4) Create tables

```powershell
python init_db.py
```

You should see: `Tables created: users, service_requests`

## 5) Run the app

```powershell
$env:FLASK_APP="run.py"
flask run
```

Open: **http://127.0.0.1:5000/**

## How to use

### Sign up (two roles)

1. Go to **Sign up**
2. Choose **Livestock farmer** or **Veterinary professional**
3. Fill name, phone, password → Submit

### Login

- **Login** with phone + password

### Farmer flow

1. **Find a vet** → search (e.g. `Mombasa, Kenya`)
2. Click **Request appointment** on a vet (must be logged in as farmer)
3. Fill the form on **Appointments** → Submit request
4. See status: `pending`, `confirmed`, or `declined`

### Vet flow

1. Sign up as **Veterinary professional**
2. Open **Appointments** → see all farmer requests
3. **Confirm** or **Decline** pending requests

### Public (no login)

- Search and view results map/list
- **Find me** uses browser geolocation (optional map)

## URLs

| Page | URL |
|------|-----|
| Home / search | `/` |
| Login | `/login` |
| Sign up | `/register` |
| Appointments | `/appointments` (login required) |
| Find me | `/location` |
| Health check | `/health` |

## Troubleshooting

| Problem | Fix |
|---------|-----|
| Database connection failed | Postgres running? Check `DATABASE_URL` in `.env` |
| `relation "users" does not exist` | Run `python init_db.py` |
| Appointments redirects to login | Expected — sign up / login first |
| Map shows "For development purposes only" | Add your own Google Maps API key in `care.html` / `location.html` (optional) |

## Project structure

```
backend/
  run.py              # entry point
  init_db.py          # create tables
  .env                # secrets (not committed)
  app/
    db_con.py         # Postgres connection + schema
    api/v1/routes.py  # all routes
    templates/        # HTML pages
```

## What was removed (minimal scope)

- Messages / chat (not implemented)
- Duplicate navbars on every page
- Demo-only appointment modals and placeholder footer links
- Hardcoded remote Heroku database URL
