"""Provider-agnostic email delivery adapter using stdlib SMTP (STARTTLS or SSL).

Production requires EMAIL_PROVIDER=smtp with encrypted STARTTLS or SSL.
No OTP codes or SMTP credentials are ever logged.
"""

from __future__ import annotations

import logging
import smtplib
import ssl
from email.message import EmailMessage
from typing import Protocol

from app.config import PLACEHOLDER_PREFIX, Settings
from app.core.errors import AppError

logger = logging.getLogger("voltnexus.email")


class EmailSender(Protocol):
    def send_otp_email(
        self,
        *,
        to_email: str,
        full_name: str,
        otp_code: str,
        purpose: str,
        ttl_minutes: int,
    ) -> None: ...


def sanitize_header_value(value: str) -> str:
    """Strip CR/LF characters to prevent email header injection."""
    return value.replace("\r", "").replace("\n", "").strip()


def _compose_otp_message(
    *,
    from_email: str,
    from_name: str,
    to_email: str,
    full_name: str,
    otp_code: str,
    purpose: str,
    ttl_minutes: int,
) -> EmailMessage:
    safe_from_name = sanitize_header_value(from_name) or "VoltNexus"
    safe_from_email = sanitize_header_value(from_email)
    safe_to_email = sanitize_header_value(to_email)
    safe_name = sanitize_header_value(full_name) or "there"
    safe_code = sanitize_header_value(otp_code)

    if purpose == "signup_verify":
        subject = "Verify your VoltNexus email address"
        action_line = "verify your VoltNexus account email address"
    elif purpose == "password_reset":
        subject = "VoltNexus password reset verification code"
        action_line = "reset your VoltNexus account password"
    else:
        raise ValueError(f"Unsupported OTP email purpose: {purpose}")

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"{safe_from_name} <{safe_from_email}>"
    msg["To"] = safe_to_email
    msg.set_content(
        f"Hello {safe_name},\n\n"
        f"Use the following 6-digit verification code to {action_line}:\n\n"
        f"    {safe_code}\n\n"
        f"This code expires in {ttl_minutes} minutes and can only be used once.\n"
        "If you did not request this, you can safely ignore this email.\n\n"
        "— VoltNexus\n"
    )
    return msg


class DisabledEmailSender:
    """Explicit fail-closed adapter used when EMAIL_PROVIDER=disabled."""

    def send_otp_email(
        self,
        *,
        to_email: str,
        full_name: str,
        otp_code: str,
        purpose: str,
        ttl_minutes: int,
    ) -> None:
        del to_email, full_name, otp_code, purpose, ttl_minutes
        raise AppError(
            code="email_not_configured",
            message="Email delivery is not configured on this server.",
            status_code=503,
        )


class SmtpEmailSender:
    """Standard SMTP sender supporting STARTTLS (e.g., port 587) and SSL (port 465)."""

    def __init__(self, settings: Settings) -> None:
        self._host = settings.smtp_host.strip()
        self._port = settings.smtp_port
        self._username = settings.smtp_username.strip()
        self._password = settings.smtp_password.strip()
        self._from_email = settings.smtp_from_email.strip()
        self._from_name = settings.smtp_from_name.strip() or "VoltNexus"
        self._security = settings.smtp_security
        self._timeout = settings.smtp_timeout_seconds

        for name, val in (
            ("SMTP_HOST", self._host),
            ("SMTP_USERNAME", self._username),
            ("SMTP_PASSWORD", self._password),
            ("SMTP_FROM_EMAIL", self._from_email),
        ):
            if not val or val.lower().startswith(PLACEHOLDER_PREFIX):
                raise RuntimeError(f"EMAIL_PROVIDER=smtp requires {name} to be configured.")

    def send_otp_email(
        self,
        *,
        to_email: str,
        full_name: str,
        otp_code: str,
        purpose: str,
        ttl_minutes: int,
    ) -> None:
        message = _compose_otp_message(
            from_email=self._from_email,
            from_name=self._from_name,
            to_email=to_email,
            full_name=full_name,
            otp_code=otp_code,
            purpose=purpose,
            ttl_minutes=ttl_minutes,
        )
        tls_context = ssl.create_default_context()
        try:
            if self._security == "ssl":
                with smtplib.SMTP_SSL(
                    self._host,
                    self._port,
                    timeout=self._timeout,
                    context=tls_context,
                ) as server:
                    server.login(self._username, self._password)
                    server.send_message(message)
            else:
                with smtplib.SMTP(
                    self._host,
                    self._port,
                    timeout=self._timeout,
                ) as server:
                    server.ehlo()
                    server.starttls(context=tls_context)
                    server.ehlo()
                    server.login(self._username, self._password)
                    server.send_message(message)
        except (smtplib.SMTPException, OSError) as exc:
            logger.error("SMTP email delivery failed (%s).", type(exc).__name__)
            raise AppError(
                code="email_delivery_failed",
                message="Unable to send verification email right now. Please try again later.",
                status_code=503,
            ) from exc


def build_email_sender(settings: Settings) -> EmailSender:
    """Create the configured EmailSender from validated settings."""
    if settings.email_provider == "smtp":
        return SmtpEmailSender(settings)
    return DisabledEmailSender()
