# 04 — Authentication Architecture (Step 2A Backend Implemented)

> **Status notice:**
> - **Implemented (backend, tested against `voltnexus_test_db` using test-only `InMemoryEmailSender`):** Argon2id password hashing, JWT access tokens with `ver` revocation, opaque rotating refresh tokens stored in `refresh_sessions` with replay detection, per-device session listing/revocation, email OTP verification (`signup_verify`) and password reset (`password_reset`) stored as keyed HMAC-SHA256 digests in `email_otp_codes`, authenticated password change, `403 email_not_verified` login gating, provider-agnostic stdlib SMTP (`STARTTLS`/`SSL`) sender, CSRF protection, and in-memory per-worker auth rate limiting.
> - **Not yet verified / not production-ready:** Real SMTP relay delivery (e.g., Brevo SMTP) has **not** been configured or tested yet, frontend auth screens (`Step 2C`) are not implemented yet, and `voltnexus_db` has **not** been migrated yet.

---

## 1. Current Auth Design

- **Access token:** Short-lived signed **JWT** (`HS256`, **15 minutes** TTL) returned in JSON and held strictly in **frontend React memory** (never `localStorage` or `sessionStorage`).
- **Refresh token:** **Opaque 48-byte CSPRNG token** (`secrets.token_urlsafe(48)`) stored in a **secure `HttpOnly` cookie** (`voltnexus_refresh`), with only its **SHA-256 hex digest** persisted in `refresh_sessions.token_hash`.
- **Rotation & replay detection:** Every `POST /api/v1/auth/refresh` locks the session row (`FOR UPDATE`), creates a replacement session row, and marks the prior row `revoked_at = now(), replaced_by_id = new_id`. Presenting an already-rotated token (`revoked_at IS NOT NULL AND replaced_by_id IS NOT NULL`) is treated as token replay: VoltNexus **revokes all active sessions for that user and increments `users.token_version`**, invalidating both refresh cookies and already-issued access JWTs immediately.
- **Global revocation via `users.token_version`:** Access JWTs carry `ver`, checked against `users.token_version` on every authenticated request (`get_current_user`). `logout-all`, `reset-password`, `change-password`, and replay detection all bump `token_version`.
- **Single-device session management:** `POST /api/v1/auth/logout` revokes only the current cookie's session. `GET /api/v1/auth/sessions` lists active non-expired sessions (never exposing `token_hash`), and `DELETE /api/v1/auth/sessions/{session_id}` revokes a single owned session (`404` for another user's ID).
- **Email verification gating:**
  - `POST /api/v1/auth/signup` stores the user unverified (`email_verified_at IS NULL`) and sends a 6-digit `signup_verify` OTP.
  - Verified duplicate email returns `409 email_exists`.
  - Unverified duplicate signup returns a generic `201` without overwriting password/name or leaking account state, silently resending a fresh OTP only when outside the resend cooldown.
  - `POST /api/v1/auth/login` verifies the Argon2id password first (returning generic `401` on wrong password, unknown email, or inactive user) and returns `403 email_not_verified` only when the password is valid and `email_verified_at IS NULL`.
  - `get_current_user` also rejects unverified users with `403 email_not_verified`.
- **OTP security (`email_otp_codes`):**
  - Generated via CSPRNG (`secrets.randbelow(1_000_000)` formatted as 6 digits).
  - Stored strictly as a **keyed HMAC-SHA256** digest using `OTP_SECRET_KEY`, bound to `f"{user_id}:{purpose}:{otp_code}"` (never plaintext, never raw SHA-256).
  - Verified with `hmac.compare_digest`.
  - Default TTL **10 minutes** (`OTP_TTL_MINUTES`), max **5 attempts** (`OTP_MAX_ATTEMPTS`), resend cooldown **60 seconds** (`OTP_RESEND_COOLDOWN_SECONDS`).
  - Issuance and resend cooldown serialize atomically per account via `SELECT ... FROM users WHERE id = %s FOR UPDATE` and PostgreSQL `clock_timestamp()` inside a single short transaction, so concurrent requests cannot bypass cooldown or create multiple active OTPs.
  - Lockout-invalidated rows (`attempts >= max_attempts`) remain counted against the cooldown; SMTP delivery failures (`attempts = 0, invalidated_at IS NOT NULL`) do not trap the user in cooldown.
  - Failed attempt increments commit **before** raising `400`; hitting `max_attempts` sets `invalidated_at`.
  - SMTP delivery executes **outside** the DB transaction; delivery failure invalidates the newly created OTP and returns `503`.
- **Email delivery adapter (`backend/app/core/email.py`):**
  - Provider-agnostic stdlib `smtplib` supporting `STARTTLS` (e.g., port `587`) and `SSL` (`465`) with default TLS verification (`ssl.create_default_context()`). Intended to work with Brevo SMTP (`smtp-relay.brevo.com:587`) or any standard SMTP provider via env vars.
  - Strips `\r`/`\n` from email header fields to prevent header injection.
  - `EMAIL_PROVIDER=disabled` uses `DisabledEmailSender`, which fails closed with `503` (never logs or mocks OTPs).
  - Production startup **fails fast** if `EMAIL_PROVIDER != "smtp"`, `OTP_SECRET_KEY` is weak/missing/placeholder, or any `SMTP_*` required field is missing/placeholder.
  - Automated tests use a test-only `InMemoryEmailSender` inside `backend/tests/` (never shipped in `app/`).
- **Password hashing:** **Argon2id** via `pwdlib[argon2]`. Password length enforced at `10..128` characters.
- **Password lifecycle:**
  - `POST /api/v1/auth/forgot-password` returns generic `202` for unknown emails and sends a `password_reset` OTP for active accounts.
  - `POST /api/v1/auth/reset-password` consumes the OTP, updates the password hash, sets `password_changed_at`, bumps `token_version`, revokes all refresh sessions, and clears the refresh cookie.
  - `POST /api/v1/auth/change-password` requires the current password, rejects reusing the same password (`422`), updates the password hash, sets `password_changed_at`, bumps `token_version`, revokes **all** active sessions, and clears the refresh cookie (forcing re-login).
- **Admin deferred:** No admin role or admin endpoints in Phase 1. Strict per-user ownership isolation applies everywhere.

---

## 2. Token Formats & Claims

- **Access JWT** (`Authorization: Bearer <token>`):
  `sub` (user UUID), `type: "access"`, `ver` (`users.token_version`), `iat`, `exp` (+15 min), `jti`.
  `decode_token()` strictly requires all 6 claims, validates `type == "access"`, UUID `sub`, and non-negative integer `ver` (rejecting booleans).
- **Refresh Cookie** (`HttpOnly` cookie `voltnexus_refresh`):
  Opaque 48-byte URL-safe CSPRNG string (not a JWT). Only its SHA-256 hex digest is stored in `refresh_sessions.token_hash`.

---

## 3. Cookie, CORS, CSRF & HTTPS Requirements

### Cookie Attributes (`voltnexus_refresh`)

| Attribute | Local Dev (`APP_ENV=development`) | Production (`APP_ENV=production`) | Purpose |
| --- | --- | --- | --- |
| `HttpOnly` | `true` | `true` | Prevents JavaScript / XSS from reading the refresh token. |
| `Secure` | `false` *(HTTP localhost only via `COOKIE_SECURE=false`)* | **`true` (mandatory)** | Sends cookie only over encrypted HTTPS connections. |
| `SameSite` | `Lax` | `Lax` *(use `Strict` if same-site only)* | Blocks cookie on most cross-site POST requests. |
| `Path` | `/api/v1/auth` | `/api/v1/auth` | Restricts cookie transmission to auth endpoints only. |
| `Max-Age` | `REFRESH_TOKEN_TTL_DAYS * 86400` | `REFRESH_TOKEN_TTL_DAYS * 86400` | Matches `refresh_sessions.expires_at`. |
| `Domain` | omitted (host-only) | omitted (host-only) | Narrowest scope; avoids leaking to sibling subdomains. |

### CORS Requirements

- Never use `allow_origins=["*"]` with `allow_credentials=True` (rejected by config validation).
- Explicit allowlist from `CORS_ORIGINS` (dev: `http://127.0.0.1:5173,http://localhost:5173`; production: `https://...` only).
- `allow_methods` restricted to `GET`, `POST`, `PATCH`, `DELETE`, `OPTIONS`; `allow_headers` restricted to `Authorization`, `Content-Type`, `X-VoltNexus-CSRF`.
- Local dev proxies `/api` and `/health` through Vite (`vite.config.js`) so browser calls are same-origin.

### CSRF Requirements

- Bearer-authenticated endpoints (`/auth/me`, `/auth/logout-all`, `/auth/change-password`, `/auth/sessions`, future battery APIs) are resistant to cookie CSRF because browsers never attach `Authorization` automatically.
- Cookie-authenticated endpoints (`POST /api/v1/auth/refresh`, `POST /api/v1/auth/logout`) enforce:
  1. `SameSite=Lax` cookie attribute.
  2. `Origin` header (or `Referer` fallback when `Origin` is absent) checked against `CORS_ORIGINS` (`403 csrf_failed` otherwise).
  3. Custom header `X-VoltNexus-CSRF: 1` compared with `hmac.compare_digest` (`403 csrf_failed` otherwise).

### HTTPS & Fail-Fast Production Config

When `APP_ENV=production`, startup validation fails fast if:
- `JWT_SECRET_KEY` is missing, `< 32` chars, or starts with `replace_with_`.
- `OTP_SECRET_KEY` is missing, `< 32` chars, or starts with `replace_with_`.
- `COOKIE_SECURE` is `false`.
- `CORS_ORIGINS` is empty or contains non-`https://` entries or `*`.
- `EMAIL_PROVIDER` is not `smtp`, or any of `SMTP_HOST`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL` is empty or starts with `replace_with_`.

---

## 4. Environment Variables (`backend/.env.example`)

```dotenv
APP_ENV=development
JWT_SECRET_KEY=replace_with_at_least_32_random_bytes
JWT_ALGORITHM=HS256
ACCESS_TOKEN_TTL_MINUTES=15
REFRESH_TOKEN_TTL_DAYS=7
COOKIE_SECURE=false
CORS_ORIGINS=http://127.0.0.1:5173,http://localhost:5173

AUTH_LOGIN_RATE_LIMIT=10
AUTH_SIGNUP_RATE_LIMIT=5
AUTH_RATE_LIMIT_WINDOW_SECONDS=900
AUTH_RATE_LIMIT_MAX_KEYS=10000
TRUSTED_PROXY_COUNT=0
AUTH_OTP_RATE_LIMIT=10
AUTH_RESEND_RATE_LIMIT=5
AUTH_FORGOT_PASSWORD_RATE_LIMIT=5
AUTH_RESET_PASSWORD_RATE_LIMIT=10
AUTH_CHANGE_PASSWORD_RATE_LIMIT=5
AUTH_REFRESH_RATE_LIMIT=30

OTP_SECRET_KEY=replace_with_at_least_32_random_bytes
OTP_TTL_MINUTES=10
OTP_MAX_ATTEMPTS=5
OTP_RESEND_COOLDOWN_SECONDS=60

# Provider-agnostic SMTP (e.g., Brevo relay: smtp-relay.brevo.com, port 587, starttls)
EMAIL_PROVIDER=disabled
SMTP_HOST=replace_with_smtp_host
SMTP_PORT=587
SMTP_USERNAME=replace_with_smtp_username
SMTP_PASSWORD=replace_with_smtp_password
SMTP_FROM_EMAIL=replace_with_verified_sender_email
SMTP_FROM_NAME=VoltNexus
SMTP_SECURITY=starttls
SMTP_TIMEOUT_SECONDS=10
```

Never commit real secrets. Never put secrets in `frontend/` or any `VITE_*` variable.

---

## 5. Authentication Endpoints (`/api/v1/auth`)

| Method & Path | Auth | Rate-Limit Bucket | Purpose |
| --- | --- | --- | --- |
| `POST /signup` | Public | `AUTH_SIGNUP_RATE_LIMIT` | Create unverified user + send `signup_verify` OTP (`201`). Returns `409` if verified email exists; silent safe resend if unverified. |
| `POST /verify-email` | Public | `AUTH_OTP_RATE_LIMIT` | Validate 6-digit `signup_verify` OTP and set `email_verified_at` (`200`). |
| `POST /resend-verification` | Public | `AUTH_RESEND_RATE_LIMIT` | Always returns generic `202`; sends `signup_verify` OTP only for unverified active users outside internal 60s cooldown. |
| `POST /login` | Public | `AUTH_LOGIN_RATE_LIMIT` | Verify password; `403 email_not_verified` if unverified; else issue access JWT + opaque refresh cookie (`200`). |
| `POST /refresh` | Cookie + CSRF | `AUTH_REFRESH_RATE_LIMIT` | Rotate opaque refresh token (`200`). Replay of rotated token revokes all sessions + bumps `token_version` (`401 session_revoked`). Clears cookie on `401`. |
| `POST /logout` | Cookie + CSRF | — | Revoke current refresh session only and clear cookie (`204`). |
| `POST /logout-all` | Bearer | — | Revoke all refresh sessions, bump `token_version`, clear cookie (`204`). |
| `POST /forgot-password` | Public | `AUTH_FORGOT_PASSWORD_RATE_LIMIT` | Always returns generic `202`; sends `password_reset` OTP only for active accounts outside internal 60s cooldown. |
| `POST /reset-password` | Public | `AUTH_RESET_PASSWORD_RATE_LIMIT` | Consume reset OTP, update password, bump `token_version`, revoke all sessions, clear cookie (`200`). |
| `POST /change-password` | Bearer | `AUTH_CHANGE_PASSWORD_RATE_LIMIT` | Verify current password, reject reuse (`422`), update password, bump `token_version`, revoke all sessions, clear cookie (`200`). |
| `GET /me` | Bearer | — | Return current verified user profile (`200`). |
| `GET /sessions` | Bearer | — | List active non-expired sessions for current user with `is_current` flag (`200`). |
| `DELETE /sessions/{session_id}` | Bearer | — | Revoke a single owned session (`204`; `404` if missing or owned by another user). |

---

## 6. Security Limitations & Honest Trade-Offs

- **In-memory rate limiting is per-worker and resets on restart.** Multi-worker production deployments must enforce rate limits at the reverse proxy, API gateway, or WAF. `X-Forwarded-For` is ignored unless `TRUSTED_PROXY_COUNT > 0`.
- **Privacy-safe cooldown responses & timing caveat:** `/resend-verification` and `/forgot-password` always return `202` with identical generic messages for unknown, verified, unverified, inactive, and cooldown-throttled emails (eliminating the `429`/`202` status oracle), while per-account cooldown suppresses duplicate emails internally and IP-level `429` rate limits apply uniformly. Because SMTP delivery currently runs synchronously on the request thread, a response-timing difference can still exist until an async email queue is introduced later.
- **No email ownership proof at syntax-validation time:** Lightweight regex validation checks format only; actual ownership proof comes from verifying the 6-digit OTP sent via SMTP.
- **Real SMTP delivery not yet verified:** Until Brevo SMTP (or another relay) credentials are configured in local `backend/.env` and an actual inbox delivery + browser E2E test passes, email auth is **not** production-ready.
- **Log redaction:** `backend/app/core/logging.py` redacts `password`, `token`, `secret`, `authorization`, `cookie`, `jwt_secret_key`, `otp_secret_key`, `smtp_password`, `otp`, and `otp_code` key-value fields.

---

## 7. Deferred Beyond Step 2A

- Real SMTP relay setup + end-to-end inbox delivery verification.
- Frontend auth pages & session UX (`Step 2C`).
- Admin role / permissions.
- OAuth2/SSO, MFA/TOTP, and team/org workspaces.
