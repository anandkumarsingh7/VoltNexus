-- VoltNexus Step 2A: Email OTP verification, password reset metadata,
-- and persistent refresh-token session storage with rotation/replay detection.
-- Executed transactionally by backend/migrations/migrate.py (no explicit BEGIN/COMMIT).
-- Deferred non-auth tables (lifecycle_events, ingestion_row_errors,
-- battery_telemetry_points, model_registry, health_predictions) are NOT created here.

ALTER TABLE users
    ADD COLUMN email_verified_at TIMESTAMPTZ,
    ADD COLUMN password_changed_at TIMESTAMPTZ;

CREATE TABLE email_otp_codes (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    purpose         VARCHAR(24) NOT NULL
                    CHECK (purpose IN ('signup_verify', 'password_reset')),
    -- Keyed HMAC-SHA256 hex digest using OTP_SECRET_KEY (never plaintext or raw SHA-256).
    code_hmac       CHAR(64) NOT NULL,
    attempts        INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    max_attempts    INTEGER NOT NULL DEFAULT 5 CHECK (max_attempts >= 1),
    expires_at      TIMESTAMPTZ NOT NULL,
    consumed_at     TIMESTAMPTZ,
    invalidated_at  TIMESTAMPTZ,
    last_sent_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (expires_at > created_at)
);

CREATE INDEX idx_email_otp_user_purpose_active
    ON email_otp_codes (user_id, purpose, created_at DESC)
    WHERE consumed_at IS NULL AND invalidated_at IS NULL;

CREATE TABLE refresh_sessions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    -- SHA-256 hex digest of a 48-byte CSPRNG opaque refresh token.
    token_hash      CHAR(64) NOT NULL UNIQUE,
    expires_at      TIMESTAMPTZ NOT NULL,
    revoked_at      TIMESTAMPTZ,
    replaced_by_id  UUID REFERENCES refresh_sessions(id) ON DELETE SET NULL,
    user_agent      VARCHAR(255),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (expires_at > created_at)
);

CREATE INDEX idx_refresh_sessions_user_active
    ON refresh_sessions (user_id)
    WHERE revoked_at IS NULL;
