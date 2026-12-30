# GrowLocal Canada — Home Services Growth Intelligence Platform

> *"Know where your next customer comes from. Understand what turns them into revenue."*

A multi-tenant B2B SaaS platform targeting Canadian home-service contractors (starting with Plumbing and HVAC, 2–10 technicians), connecting local search visibility, online reputation, lead capture, and Field Service Management (FSM) revenue outcomes.

## Project Status

- **Phase 0 (Research, Feasibility & Architecture):** Complete
- **Phase 1 (SaaS Foundation, Auth, Multi-Tenancy, RBAC & Audit Logs):** Complete (awaiting Phase 2 approval)

## Repository Structure

```text
growlocal/
├── apps/
│   ├── api/          # FastAPI + SQLAlchemy 2.0 + Alembic + Celery + pytest
│   └── web/          # Next.js 15 + React 19 + TypeScript + Tailwind CSS
├── docs/             # Architecture, PRD, DB, API, Security, Roadmap & Testing docs
├── docker-compose.yml
├── .env.example
└── CHANGELOG.md
```

## Quick Start (Local Development)

### Backend (`apps/api`)
```powershell
cd apps/api
.\.venv\Scripts\uvicorn.exe app.main:app --reload
```

### Run Automated Tests (`apps/api`)
```powershell
cd apps/api
.\.venv\Scripts\pytest.exe -v
```

### Frontend (`apps/web`)
```powershell
cd apps/web
npm run dev
```

### Docker Compose (PostgreSQL + Redis + API + Celery + Web)
```powershell
docker compose up --build
```
