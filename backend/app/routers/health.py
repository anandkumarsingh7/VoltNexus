"""Health and database readiness endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from app.config import Settings, get_settings
from app.core.errors import error_response
from app.db import check_readiness


def build_health_payload(current_settings: Settings) -> dict:
    """Build /health payload; omit database metadata in production."""
    payload: dict = {
        "status": "ok",
        "service": "voltnexus-api",
        "phase": 0,
    }
    if current_settings.app_env != "production":
        payload["database"] = {
            "name": current_settings.db_name,
            "host": current_settings.db_host,
            "port": current_settings.db_port,
            "credentials_configured": current_settings.credentials_configured,
        }
    return payload


def build_health_router(settings_override: Settings | None = None) -> APIRouter:
    router = APIRouter(tags=["health"])

    @router.get("/health")
    def health():
        current_settings = settings_override if settings_override is not None else get_settings()
        return build_health_payload(current_settings)

    @router.get("/health/ready")
    def health_ready():
        current_settings = settings_override if settings_override is not None else get_settings()
        if check_readiness(timeout=float(current_settings.db_pool_timeout_seconds)):
            return {
                "status": "ready",
                "service": "voltnexus-api",
                "database": {"status": "ok"},
            }
        return error_response(
            status_code=503,
            code="service_unavailable",
            message="Database is not ready.",
        )

    return router
