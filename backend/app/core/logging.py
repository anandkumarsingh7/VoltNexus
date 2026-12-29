"""Basic structured logging setup with secret/header redaction."""

from __future__ import annotations

import logging
import re

REDACTED = "[REDACTED]"

_BEARER_PATTERN = re.compile(r"(?i)\b(bearer)\s+[A-Za-z0-9\-._~+/]+=*")
_KEY_VALUE_PATTERN = re.compile(
    r"(?i)\b(password|passwd|secret|jwt_secret_key|otp_secret_key|smtp_password|otp|otp_code|authorization|cookie|set-cookie|token|refresh_token|access_token)"
    r"(\s*[:=]\s*)(\"[^\"]*\"|'[^']*'|[^\s,;]+)"
)


def redact_sensitive_text(message: str) -> str:
    """Mask common credentials, cookies, tokens, and Authorization values."""
    redacted = _BEARER_PATTERN.sub(r"\1 " + REDACTED, message)
    return _KEY_VALUE_PATTERN.sub(rf"\1\2{REDACTED}", redacted)


class SensitiveDataFilter(logging.Filter):
    """Logging filter that redacts sensitive fields before emission."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            rendered = record.getMessage()
        except Exception:
            return True
        sanitized = redact_sensitive_text(rendered)
        if sanitized != rendered:
            record.msg = sanitized
            record.args = ()
        return True


def configure_logging(level: str = "INFO") -> None:
    """Configure application logging idempotently with secret redaction."""
    root_logger = logging.getLogger()
    numeric_level = getattr(logging, level.upper(), logging.INFO)

    if not root_logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
        )
        root_logger.addHandler(handler)

    root_logger.setLevel(numeric_level)
    for handler in root_logger.handlers:
        if not any(isinstance(f, SensitiveDataFilter) for f in handler.filters):
            handler.addFilter(SensitiveDataFilter())
