# Changelog

All notable changes to this project are documented in this file.

## [0.1.0] - 2026-12-30 (Phase 1: SaaS Foundation)
### Added
- Multi-tenant FastAPI backend (`apps/api`) with JWT access/refresh auth, bcrypt password hashing, RBAC (`owner`, `manager`, `viewer`, `agency_advisor`), businesses, Canadian locations, and immutable audit logs.
- Alembic migration `0001_phase1_foundation` with PostgreSQL Row-Level Security (RLS) policies on all tenant-scoped tables.
- Celery + Redis worker skeleton (`app.workers.celery_app`).
- Next.js + TypeScript + Tailwind CSS frontend (`apps/web`) with `/login`, `/register`, `/`, and `/settings` using the brand palette (`#10283D`, `#176B87`, `#66D9C2`, `#F2F5F8`).
- Automated pytest suite (`tests/test_tenant_isolation.py`) verifying cross-tenant data isolation, RBAC enforcement, and token-type validation.
- Docker Compose and environment configuration (`.env.example`, `docker-compose.yml`).
- Project documentation in `docs/`.
