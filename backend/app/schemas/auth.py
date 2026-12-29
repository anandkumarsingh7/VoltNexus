"""Authentication, email OTP, password reset/change, and session schemas.

Email validation uses lightweight regex syntax checking (no email-validator
dependency). Real email ownership is verified via the 6-digit email OTP flow.
"""

from __future__ import annotations

import re
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$")
OTP_REGEX = re.compile(r"^[0-9]{6}$")
MAX_EMAIL_LENGTH = 320
MIN_PASSWORD_LENGTH = 10
MAX_PASSWORD_LENGTH = 128


def _normalize_and_validate_email(raw: str) -> str:
    email = raw.strip().lower()
    if not email or len(email) > MAX_EMAIL_LENGTH:
        raise ValueError("Enter a valid email address.")
    if ".." in email or not EMAIL_REGEX.fullmatch(email):
        raise ValueError("Enter a valid email address.")
    local_part = email.split("@", 1)[0]
    if local_part.startswith(".") or local_part.endswith("."):
        raise ValueError("Enter a valid email address.")
    return email


def _validate_new_password(value: str) -> str:
    if not value.strip():
        raise ValueError("Password must not be blank or whitespace only.")
    return value


def _validate_otp_code(value: str) -> str:
    cleaned = value.strip()
    if not OTP_REGEX.fullmatch(cleaned):
        raise ValueError("Verification code must be exactly 6 digits.")
    return cleaned


class SignupRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=False)

    email: str = Field(..., min_length=3, max_length=MAX_EMAIL_LENGTH)
    password: str = Field(..., min_length=MIN_PASSWORD_LENGTH, max_length=MAX_PASSWORD_LENGTH)
    full_name: str = Field(..., min_length=1, max_length=120)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _normalize_and_validate_email(value)

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return _validate_new_password(value)

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Full name must not be blank.")
        return cleaned


class SignupResponse(BaseModel):
    email: str
    verification_required: bool = True
    message: str


class LoginRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=False)

    email: str = Field(..., min_length=3, max_length=MAX_EMAIL_LENGTH)
    password: str = Field(..., min_length=1, max_length=MAX_PASSWORD_LENGTH)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _normalize_and_validate_email(value)


class EmailOnlyRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=False)

    email: str = Field(..., min_length=3, max_length=MAX_EMAIL_LENGTH)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _normalize_and_validate_email(value)


class VerifyEmailRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=False)

    email: str = Field(..., min_length=3, max_length=MAX_EMAIL_LENGTH)
    code: str = Field(..., min_length=6, max_length=12)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _normalize_and_validate_email(value)

    @field_validator("code")
    @classmethod
    def validate_code(cls, value: str) -> str:
        return _validate_otp_code(value)


class ResetPasswordRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=False)

    email: str = Field(..., min_length=3, max_length=MAX_EMAIL_LENGTH)
    code: str = Field(..., min_length=6, max_length=12)
    new_password: str = Field(..., min_length=MIN_PASSWORD_LENGTH, max_length=MAX_PASSWORD_LENGTH)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _normalize_and_validate_email(value)

    @field_validator("code")
    @classmethod
    def validate_code(cls, value: str) -> str:
        return _validate_otp_code(value)

    @field_validator("new_password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return _validate_new_password(value)


class ChangePasswordRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=False)

    current_password: str = Field(..., min_length=1, max_length=MAX_PASSWORD_LENGTH)
    new_password: str = Field(..., min_length=MIN_PASSWORD_LENGTH, max_length=MAX_PASSWORD_LENGTH)

    @field_validator("new_password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return _validate_new_password(value)


class MessageResponse(BaseModel):
    message: str


class UserResponse(BaseModel):
    id: UUID
    email: str
    full_name: str
    email_verified: bool
    email_verified_at: datetime | None = None
    created_at: datetime


class AccessTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class SessionResponse(BaseModel):
    id: UUID
    created_at: datetime
    expires_at: datetime
    user_agent: str | None = None
    is_current: bool


class SessionsListResponse(BaseModel):
    items: list[SessionResponse]
