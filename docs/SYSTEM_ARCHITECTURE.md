# System Architecture

- **Frontend:** Next.js 15, React 19, TypeScript, Tailwind CSS (`apps/web`)
- **Backend:** Python, FastAPI, SQLAlchemy 2.0, Alembic (`apps/api`)
- **Database:** PostgreSQL 16 with Row-Level Security (SQLite supported for local unit tests)
- **Async Workers:** Redis 7 + Celery
- **AI Layer (Phase 5):** Provider-independent abstraction supporting Gemini, OpenAI, and Anthropic
- **Data Residency:** `ca-central-1` (Canada)
