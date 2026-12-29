from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import Settings, get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging


def _build_health_payload(current_settings: Settings) -> dict:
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


def create_app(settings: Settings | None = None) -> FastAPI:
    configure_logging()
    app_settings = settings if settings is not None else get_settings()
    app_settings.validate_runtime()

    application = FastAPI(
        title="VoltNexus API",
        version="0.1.0",
        docs_url=None if app_settings.app_env == "production" else "/docs",
        redoc_url=None if app_settings.app_env == "production" else "/redoc",
        openapi_url=None if app_settings.app_env == "production" else "/openapi.json",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(app_settings.cors_origins),
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-VoltNexus-CSRF"],
    )

    register_exception_handlers(application)

    @application.get("/health")
    def health():
        current_settings = settings if settings is not None else get_settings()
        return _build_health_payload(current_settings)

    return application


app = create_app()


def health():
    """Backwards-compatible Phase 0 helper for direct Python calls."""
    return _build_health_payload(get_settings())
