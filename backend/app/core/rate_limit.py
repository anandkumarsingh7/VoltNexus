"""Minimal in-memory sliding-window rate limiter for auth endpoints.

Protects login, signup, refresh, email OTP verification, resend,
forgot-password, reset-password, and change-password routes using
separate per-route IP buckets.

IMPORTANT LIMITATION:
This limiter stores counters strictly in local process memory. Limits are
per-worker and reset whenever the process restarts. For multi-worker or
Internet-facing production deployments, enforce rate limiting at the reverse
proxy or WAF layer (for example, Nginx limit_req, Caddy, or a cloud WAF).
"""

from __future__ import annotations

import math
import threading
import time
from collections import OrderedDict, deque
from collections.abc import Callable

from fastapi import Depends, Request

from app.config import Settings
from app.core.deps import get_app_settings
from app.core.errors import AppError

_SWEEP_INTERVAL = 256


class SlidingWindowRateLimiter:
    """Thread-safe, memory-bounded sliding-window rate limiter."""

    def __init__(
        self,
        *,
        max_requests: int,
        window_seconds: int,
        max_keys: int = 10000,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if max_requests < 1:
            raise ValueError("max_requests must be >= 1.")
        if window_seconds < 1:
            raise ValueError("window_seconds must be >= 1.")
        if max_keys < 1:
            raise ValueError("max_keys must be >= 1.")

        self.max_requests = max_requests
        self.window_seconds = float(window_seconds)
        self.max_keys = max_keys
        self._clock = clock
        self._buckets: OrderedDict[str, deque[float]] = OrderedDict()
        self._lock = threading.Lock()
        self._ops = 0

    def _prune_bucket(self, bucket: deque[float], cutoff: float) -> None:
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

    def _sweep_expired(self, cutoff: float) -> None:
        expired_keys = [
            key
            for key, bucket in self._buckets.items()
            if (self._prune_bucket(bucket, cutoff) or not bucket)
        ]
        for key in expired_keys:
            self._buckets.pop(key, None)

    def check(self, key: str) -> tuple[bool, int]:
        """Record an attempt for `key` if allowed.

        Returns (allowed, retry_after_seconds). When allowed is True,
        retry_after_seconds is 0.
        """
        now = self._clock()
        cutoff = now - self.window_seconds

        with self._lock:
            self._ops += 1
            if self._ops % _SWEEP_INTERVAL == 0:
                self._sweep_expired(cutoff)

            bucket = self._buckets.get(key)
            if bucket is not None:
                self._prune_bucket(bucket, cutoff)
                if not bucket:
                    self._buckets.pop(key, None)
                    bucket = None

            if bucket is not None and len(bucket) >= self.max_requests:
                self._buckets.move_to_end(key)
                retry_after = max(1, math.ceil((bucket[0] + self.window_seconds) - now))
                return False, retry_after

            if bucket is None:
                if len(self._buckets) >= self.max_keys:
                    self._sweep_expired(cutoff)
                while len(self._buckets) >= self.max_keys:
                    self._buckets.popitem(last=False)
                bucket = deque()
                self._buckets[key] = bucket

            bucket.append(now)
            self._buckets.move_to_end(key)
            return True, 0


def resolve_client_ip(request: Request, trusted_proxy_count: int) -> str:
    """Resolve the client IP without trusting forwarded headers by default.

    When trusted_proxy_count == 0, X-Forwarded-For and other proxy headers are
    completely ignored. When >= 1, selects the hop added by the outermost
    trusted proxy (counting from the right of X-Forwarded-For), falling back
    to request.client.host if the header is missing or malformed.
    """
    direct_host = request.client.host if request.client and request.client.host else "unknown"
    if trusted_proxy_count < 1:
        return direct_host

    forwarded_for = request.headers.get("x-forwarded-for", "")
    hops = [part.strip() for part in forwarded_for.split(",") if part.strip()]
    if len(hops) >= trusted_proxy_count:
        return hops[-trusted_proxy_count]
    return direct_host


def _enforce_limiter(request: Request, limiter: SlidingWindowRateLimiter, prefix: str, settings: Settings) -> None:
    client_ip = resolve_client_ip(request, settings.trusted_proxy_count)
    allowed, retry_after = limiter.check(f"{prefix}:{client_ip}")
    if not allowed:
        raise AppError(
            code="too_many_requests",
            message="Too many attempts. Please try again later.",
            status_code=429,
            headers={"Retry-After": str(retry_after)},
        )


def enforce_login_rate_limit(
    request: Request,
    settings: Settings = Depends(get_app_settings),
) -> None:
    """FastAPI dependency enforcing the login-only rate limiter."""
    _enforce_limiter(request, request.app.state.login_rate_limiter, "login", settings)


def enforce_signup_rate_limit(
    request: Request,
    settings: Settings = Depends(get_app_settings),
) -> None:
    """FastAPI dependency enforcing the signup-only rate limiter."""
    _enforce_limiter(request, request.app.state.signup_rate_limiter, "signup", settings)


def enforce_otp_rate_limit(
    request: Request,
    settings: Settings = Depends(get_app_settings),
) -> None:
    """FastAPI dependency enforcing the email OTP verification rate limiter."""
    _enforce_limiter(request, request.app.state.otp_rate_limiter, "otp", settings)


def enforce_resend_rate_limit(
    request: Request,
    settings: Settings = Depends(get_app_settings),
) -> None:
    """FastAPI dependency enforcing the resend verification email rate limiter."""
    _enforce_limiter(request, request.app.state.resend_rate_limiter, "resend", settings)


def enforce_forgot_password_rate_limit(
    request: Request,
    settings: Settings = Depends(get_app_settings),
) -> None:
    """FastAPI dependency enforcing the forgot-password rate limiter."""
    _enforce_limiter(
        request, request.app.state.forgot_password_rate_limiter, "forgot_password", settings
    )


def enforce_reset_password_rate_limit(
    request: Request,
    settings: Settings = Depends(get_app_settings),
) -> None:
    """FastAPI dependency enforcing the reset-password rate limiter."""
    _enforce_limiter(
        request, request.app.state.reset_password_rate_limiter, "reset_password", settings
    )


def enforce_change_password_rate_limit(
    request: Request,
    settings: Settings = Depends(get_app_settings),
) -> None:
    """FastAPI dependency enforcing the change-password rate limiter."""
    _enforce_limiter(
        request, request.app.state.change_password_rate_limiter, "change_password", settings
    )


def enforce_refresh_rate_limit(
    request: Request,
    settings: Settings = Depends(get_app_settings),
) -> None:
    """FastAPI dependency enforcing the token refresh rate limiter."""
    _enforce_limiter(
        request, request.app.state.refresh_rate_limiter, "refresh", settings
    )
