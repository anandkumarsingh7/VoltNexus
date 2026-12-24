# 04 — Authentication Architecture (Planned — Phase 1)

> **Status notice:** Authentication is **Planned (Phase 1 MVP)** and **not implemented yet**. No `users` table, password hashing library, JWT logic, or login UI exists in Phase 0.

---

## 1. Approved Auth Design

- **Access token:** Short-lived signed **JWT** (`HS256`, **15 minutes** TTL) returned in JSON and held strictly in **frontend React memory** (never `localStorage` or `sessionStorage`).
- **Refresh token:** Signed **JWT** (`HS256`, `type: "refresh"`, **7 days** TTL) stored in a **secure `HttpOnly` cookie**.
- **Lean Phase 1 choice (`refresh_sessions` deferred):** To keep the Phase 1 database core to 5 tables, refresh tokens are stateless signed JWTs carrying a `ver` claim matched against `users.token_version`.
  - **What works cleanly:** Signup, login, automatic reload refresh, browser logout (cookie cleared), and **global logout / password-change invalidation** (`POST /api/v1/auth/logout-all` increments `users.token_version`, immediately invalidating all issued refresh cookies).
  - **Known trade-off:** Stateless refresh JWTs with `users.token_version` support **global token revocation** (e.g., `POST /api/v1/auth/logout-all` or password change) and browser logout (cookie cleared), **but do not provide per-device session management or refresh-token replay detection**. These capabilities are **deferred beyond MVP** (and would be added via the deferred `refresh_sessions` table in a later SQL migration if required).
- **Password hashing:** **Argon2id** (`pwdlib[argon2]` or `argon2-cffi` — verify Python `3.14.8` wheel availability before installing; avoid deprecated `passlib`).
- **Admin deferred:** No admin role or admin endpoints in Phase 1. Strict **per-user ownership isolation** (`owner_id == current_user.id`) applies to every battery, ingestion job, cycle query, and dashboard summary.

---

## 2. Token Claims

- **Access JWT** (`Authorization: Bearer <token>`):
  `sub` (user UUID), `type: "access"`, `iat`, `exp` (+15 min), `jti`.
- **Refresh JWT** (`HttpOnly` cookie `voltnexus_refresh`):
  `sub` (user UUID), `type: "refresh"`, `ver` (`users.token_version`), `iat`, `exp` (+7 days), `jti`.
- Always verify `type` explicitly so a refresh token can never be accepted as an access token (and vice versa).

---

## 3. Cookie, CORS, CSRF & HTTPS Requirements

### Cookie Attributes (`voltnexus_refresh`)

| Attribute | Local Dev (`APP_ENV=development`) | Production (`APP_ENV=production`) | Purpose |
| --- | --- | --- | --- |
| `HttpOnly` | `true` | `true` | Prevents JavaScript / XSS from reading the refresh token. |
| `Secure` | `false` *(HTTP localhost only via `COOKIE_SECURE=false`)* | **`true` (mandatory)** | Sends cookie only over encrypted HTTPS connections. |
| `SameSite` | `Lax` | `Lax` *(use `Strict` if same-site only)* | Blocks cookie on most cross-site POST requests. |
| `Path` | `/api/v1/auth` | `/api/v1/auth` | Restricts cookie transmission to auth endpoints only. |
| `Max-Age` | `REFRESH_TOKEN_TTL_DAYS * 86400` | `REFRESH_TOKEN_TTL_DAYS * 86400` | Matches JWT `exp`. |
| `Domain` | omitted (host-only) | omitted (host-only) | Narrowest scope; avoids leaking to sibling subdomains. |

### CORS Requirements

- Never use `allow_origins=["*"]` when `allow_credentials=True` (browsers reject it and it is unsafe).
- Configure an explicit allowlist from `CORS_ORIGINS` (e.g., `http://127.0.0.1:5173,http://localhost:5173` in dev; exact `https://...` origin in production).
- Set `allow_credentials=True` on FastAPI `CORSMiddleware`, explicit `allow_methods` (`GET`, `POST`, `PATCH`, `DELETE`, `OPTIONS`), and explicit `allow_headers` (`Authorization`, `Content-Type`, `X-VoltNexus-CSRF`).
- **Preferred local dev setup:** Proxy `/api` and `/health` through Vite (`vite.config.js` `server.proxy` → `http://127.0.0.1:8000`) so browser traffic is **same-origin** during development, reducing cookie/CORS friction.

### CSRF Requirements

- Standard API endpoints (`/api/v1/batteries`, `/ingestions`, `/dashboard`, `/auth/me`, `/auth/logout-all`) authenticate via `Authorization: Bearer <access_token>` from memory—browsers do **not** attach that header automatically, so they are naturally resistant to cookie CSRF.
- Cookie-authenticated endpoints (`POST /api/v1/auth/refresh`, `POST /api/v1/auth/logout`) **must** enforce all three defenses:
  1. `SameSite=Lax` cookie attribute.
  2. Validate the request `Origin` header (or `Referer` fallback when `Origin` is absent) against the `CORS_ORIGINS` allowlist; reject unexpected origins with `403`.
  3. Require a custom header (e.g., `X-VoltNexus-CSRF: 1`) on `POST /auth/refresh` and `POST /auth/logout` so simple cross-site HTML `<form>` posts cannot trigger them. *(With cross-origin setups, this triggers a CORS preflight restricted by `CORS_ORIGINS`.)*

### HTTPS Requirements

- **Production must serve both frontend and API strictly over HTTPS** (TLS terminated at reverse proxy such as Nginx/Caddy/cloud load balancer; forward `X-Forwarded-Proto`).
- Enable **HSTS** (`Strict-Transport-Security`) at the reverse proxy once TLS is verified.
- FastAPI startup validation **must fail fast** when `APP_ENV=production` if:
  - `COOKIE_SECURE` is `false`,
  - `JWT_SECRET_KEY` is missing, shorter than 32 bytes, or equals a placeholder, or
  - `CORS_ORIGINS` is empty or contains `http://` or `*`.

---

## 4. Planned Environment Variables (`backend/.env.example` — NOT Added Yet)

```dotenv
APP_ENV=development
JWT_SECRET_KEY=replace_with_at_least_32_random_bytes
JWT_ALGORITHM=HS256
ACCESS_TOKEN_TTL_MINUTES=15
REFRESH_TOKEN_TTL_DAYS=7
COOKIE_SECURE=false
CORS_ORIGINS=http://127.0.0.1:5173,http://localhost:5173
MAX_UPLOAD_MB=10
```

Never commit real secrets. Never put secrets in `frontend/` or any `VITE_*` variable (those are bundled publicly into client JavaScript).

---

## 5. Authentication Flow Sequence

```mermaid
sequenceDiagram
    participant UI as React App (Memory Token)
    participant API as FastAPI /api/v1/auth
    participant DB as PostgreSQL

    Note over UI,DB: Signup
    UI->>API: POST /auth/signup (email, password, full_name)
    API->>API: Normalize email, validate password, hash with Argon2id
    API->>DB: INSERT INTO users (token_version = 0)
    DB-->>API: user row (or 23505 -> 409 Conflict)
    API-->>UI: 201 Created (profile only, no password_hash)

    Note over UI,DB: Login
    UI->>API: POST /auth/login (email, password)
    API->>DB: SELECT user by lower(email)
    API->>API: Constant-time Argon2id verify + check is_active
    API-->>UI: 200 OK (access_token in body) + Set-Cookie: voltnexus_refresh (HttpOnly)

    Note over UI,DB: Protected Call
    UI->>API: GET /api/v1/batteries (Authorization: Bearer access_token)
    API->>API: Verify JWT sig, exp, type='access'
    API->>DB: SELECT batteries WHERE owner_id = sub
    API-->>UI: 200 OK

    Note over UI,DB: Page Reload / Refresh
    UI->>API: POST /auth/refresh (Cookie + X-VoltNexus-CSRF + Origin)
    API->>API: Check Origin + custom header + verify refresh JWT sig, exp, type='refresh'
    API->>DB: Verify user exists, is_active = TRUE, token_version == ver
    API-->>UI: 200 OK (new access_token in memory)

    Note over UI,DB: Logout / Logout-All
    UI->>API: POST /auth/logout (Cookie + X-VoltNexus-CSRF + Origin)
    API-->>UI: 204 No Content + clear cookie (UI clears memory token)
    UI->>API: POST /auth/logout-all (Bearer access_token)
    API->>DB: UPDATE users SET token_version = token_version + 1
    API-->>UI: 204 No Content + clear cookie
```

---

## 6. Additional Security Checklist (Before Release)

- [ ] Normalize emails (`strip().lower()`) before lookup and insert.
- [ ] Password policy: minimum 10 chars, maximum 128 chars (prevents hashing DoS), reject blank/whitespace-only passwords.
- [ ] Identical generic error (`"Invalid email or password"`) on unknown email, wrong password, or inactive account.
- [ ] Never log passwords, JWTs, cookies, or `Authorization` headers.
- [ ] Rate-limit `/auth/login` and `/auth/signup` (reverse-proxy `limit_req` in prod; lightweight limiter optional in dev).
- [ ] Tests cover: duplicate email (`409`), bad credentials (`401`), expired access token (`401`), refresh token used as access token (`401`), `logout-all` invalidating old refresh cookie (`401`), missing CSRF header/bad `Origin` (`403`), and cross-user battery access (`404`).

---

## 7. Deferred Beyond Phase 1

- `refresh_sessions` table for per-device revocation and rotation replay detection.
- Admin role / permissions.
- Email verification and SMTP password reset.
- OAuth2/SSO, MFA/TOTP, and team/org workspaces.
