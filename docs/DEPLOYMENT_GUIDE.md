# Deployment Guide

## Containerized Stack (Docker Compose)
1. Copy `.env.example` to `.env` and set a strong `SECRET_KEY` and database credentials.
2. Run `docker compose up --build`.
3. `api` automatically runs `alembic upgrade head` on startup before launching Uvicorn.

## Production Checklist (Phase 7)
- Deploy in `ca-central-1` (Canada) for PIPEDA / Quebec Law 25 data residency.
- Enforce TLS termination, managed PostgreSQL backups, and KMS-encrypted OAuth token storage.
