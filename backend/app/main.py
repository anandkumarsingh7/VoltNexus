from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import Settings, get_settings
from app.core.email import EmailSender, build_email_sender
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.core.rate_limit import SlidingWindowRateLimiter
from app.db import close_pool, init_pool
from app.routers.auth import router as auth_router
from app.routers.health import build_health_payload, build_health_router


def create_app(
    settings: Settings | None = None,
    *,
    manage_pool: bool = True,
    email_sender: EmailSender | None = None,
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

    application.state.settings = app_settings
    application.state.email_sender = (
        email_sender if email_sender is not None else build_email_sender(app_settings)
    )
    window = app_settings.auth_rate_limit_window_seconds
    max_keys = app_settings.auth_rate_limit_max_keys
    application.state.login_rate_limiter = SlidingWindowRateLimiter(
        max_requests=app_settings.auth_login_rate_limit,
        window_seconds=window,
        max_keys=max_keys,
    )
    application.state.signup_rate_limiter = SlidingWindowRateLimiter(
        max_requests=app_settings.auth_signup_rate_limit,
        window_seconds=window,
        max_keys=max_keys,
    )
    application.state.otp_rate_limiter = SlidingWindowRateLimiter(
        max_requests=app_settings.auth_otp_rate_limit,
        window_seconds=window,
        max_keys=max_keys,
    )
    application.state.resend_rate_limiter = SlidingWindowRateLimiter(
        max_requests=app_settings.auth_resend_rate_limit,
        window_seconds=window,
        max_keys=max_keys,
    )
    application.state.forgot_password_rate_limiter = SlidingWindowRateLimiter(
        max_requests=app_settings.auth_forgot_password_rate_limit,
        window_seconds=window,
        max_keys=max_keys,
    )
    application.state.reset_password_rate_limiter = SlidingWindowRateLimiter(
        max_requests=app_settings.auth_reset_password_rate_limit,
        window_seconds=window,
        max_keys=max_keys,
    )
    application.state.change_password_rate_limiter = SlidingWindowRateLimiter(
        max_requests=app_settings.auth_change_password_rate_limit,
        window_seconds=window,
        max_keys=max_keys,
    )
    application.state.refresh_rate_limiter = SlidingWindowRateLimiter(
        max_requests=app_settings.auth_refresh_rate_limit,
        window_seconds=window,
        max_keys=max_keys,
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
    application.include_router(auth_router)

    return application


app = create_app()


def health():
    """Backwards-compatible Phase 0 helper for direct Python calls."""
    return build_health_payload(get_settings())
