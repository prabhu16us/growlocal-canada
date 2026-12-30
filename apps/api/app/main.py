from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import (
    advisor,
    audit_logs,
    auth,
    billing,
    businesses,
    customers,
    dashboard,
    google_oauth,
    growth,
    health,
    integrations,
    leads,
    public,
    reputation,
    tenants,
    users,
    visibility,
)
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Canadian Home Services Growth Intelligence Platform API (Phase 1 Foundation)",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


app.include_router(health.router)
app.include_router(auth.router, prefix="/api/v1")
app.include_router(tenants.router, prefix="/api/v1")
app.include_router(users.router, prefix="/api/v1")
app.include_router(businesses.router, prefix="/api/v1")
app.include_router(audit_logs.router, prefix="/api/v1")
app.include_router(integrations.router, prefix="/api/v1")
app.include_router(google_oauth.router, prefix="/api/v1")
app.include_router(visibility.router, prefix="/api/v1")
app.include_router(reputation.router, prefix="/api/v1")
app.include_router(leads.router, prefix="/api/v1")
app.include_router(growth.router, prefix="/api/v1")
app.include_router(advisor.router, prefix="/api/v1")
app.include_router(customers.router, prefix="/api/v1")
app.include_router(dashboard.router, prefix="/api/v1")
app.include_router(billing.router, prefix="/api/v1")
app.include_router(public.router, prefix="/api/v1")
