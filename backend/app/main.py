from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import Settings, get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.db import close_pool, init_pool
from app.routers.health import build_health_payload, build_health_router


def create_app(
    settings: Settings | None = None,
    *,
    manage_pool: bool = True,
) -> FastAPI:
    configure_logging()
    app_settings = settings if settings is not None else get_settings()
    app_settings.validate_runtime()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        if manage_pool and app_settings.credentials_configured:
            init_pool(app_settings)
        try:
            yield
        finally:
            if manage_pool:
                close_pool()

    application = FastAPI(
        title="VoltNexus API",
        version="0.1.0",
        docs_url=None if app_settings.app_env == "production" else "/docs",
        redoc_url=None if app_settings.app_env == "production" else "/redoc",
        openapi_url=None if app_settings.app_env == "production" else "/openapi.json",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(app_settings.cors_origins),
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-VoltNexus-CSRF"],
    )

    register_exception_handlers(application)
    application.include_router(build_health_router(settings))

    return application


app = create_app()


def health():
    """Backwards-compatible Phase 0 helper for direct Python calls."""
    return build_health_payload(get_settings())
