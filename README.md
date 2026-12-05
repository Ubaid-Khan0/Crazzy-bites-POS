# CRAZZY BITES — Ordering & Restaurant Management

Production-oriented single-shop ordering platform with a React frontend and FastAPI backend.

## Phase status

- Phase 1: architecture and database design completed.
- Phase 2: FastAPI/React foundation, models, configuration, and migrations implemented.
- Authentication, ordering workflows, admin operations, and realtime features belong to later approved phases.

## Architecture

- `frontend/`: React, TypeScript, Vite, Tailwind CSS, Axios.
- `backend/`: FastAPI, SQLAlchemy 2, Pydantic settings, Alembic, pytest.
- MySQL is the authoritative database.
- Redis is reserved for rate limiting, OTP state, caching, and ephemeral coordination.
- Payment screenshots will use private storage and authorized download routes.

## Local setup

Requirements: Python 3.13+, Node.js 24+, Docker Desktop.

```powershell
Copy-Item .env.example .env
docker compose up -d mysql redis

& "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe" -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".\backend[dev]"
.\.venv\Scripts\alembic.exe -c backend\alembic.ini upgrade head
.\.venv\Scripts\uvicorn.exe app.main:app --app-dir backend --reload

Set-Location frontend
npm install
npm run dev
```

Backend: `http://127.0.0.1:8000`  
API docs: `http://127.0.0.1:8000/docs`  
Frontend: `http://127.0.0.1:5173`

## Verification

```powershell
.\.venv\Scripts\python.exe -m pytest backend\tests
.\.venv\Scripts\ruff.exe check backend
Set-Location frontend
npm run lint
npm run build
```

## Missing business configuration

Do not invent these values: official logo and food images, products and prices, phone/address/coordinates, opening hours, JazzCash/Easypaisa details, delivery zones/charges, maps provider, SMTP provider, storage provider, production domain, and hosting environment.

