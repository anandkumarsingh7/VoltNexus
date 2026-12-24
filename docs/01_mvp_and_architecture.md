# 01 — Complete Roadmap, Phase 1 MVP Scope & Technology Architecture

> **Status notice:** Only the Phase 0 skeleton described under **Implemented (Phase 0)** exists today. All Phase 1 and Phase 2+ modules, tables, endpoints, and tooling additions below are **planned**.

---

## 1. Approved Phase 1A Decisions Summary

1. **Lean Phase 1 database core:** Prioritize `users`, `batteries`, `ingestion_jobs`, `battery_cycle_summaries`, and `schema_migrations`. Defer `refresh_sessions`, `lifecycle_events`, and `ingestion_row_errors` unless a concrete Phase 1 requirement justifies promoting one.
2. **Strict per-user isolation; admin deferred:** No admin UI, endpoints, or permission branching in MVP. Every user accesses only their own batteries and related records.
3. **One battery per CSV; cycle-summary first:** Phase 1 accepts cycle-summary CSV files scoped to a single `battery_id`. High-frequency time-series telemetry is deferred to a later phase.
4. **Strict CSV validation by default:** Invalid uploads roll back all measurement rows and return clear, actionable errors. Design allows adding partial ingestion later.
5. **Numbered SQL migrations on `psycopg 3`:** Keep the existing `psycopg 3` driver with `schema_migrations` tracking. **Do not introduce SQLAlchemy or Alembic.**
6. **In-memory access token + `HttpOnly` refresh cookie:** Short-lived JWT access token held in frontend memory; refresh token delivered in a secure `HttpOnly` cookie with documented cookie, CORS, CSRF, and HTTPS rules.
7. **`80%` default configurable EOL SoH threshold:** Clearly labeled everywhere as a **project assumption**, *not* a universal battery safety standard.
8. **Preserve the complete VoltNexus scope:** User Authentication, Battery Intelligence, Digital Twin, Fleet Intelligence, Second-Life Engine, Circular Optimizer, and Reports & Insights all remain on the roadmap.
9. **Candidate dataset:** **NASA PCoE** is the initial candidate dataset, **not finalized** until its schema, format, licensing, and suitability are validated.

---

## 2. Complete VoltNexus Module Roadmap vs. Phase 1 MVP

> *Source note:* The repository currently contains no separate written plan document beyond the root `README.md` (`EV Battery Lifecycle Intelligence & Circular Energy Platform`). The 7 modules below capture the complete approved VoltNexus scope confirmed during Phase 1A planning.

| Module | Status | Phase 1 MVP Scope | Roadmap (Phase 2+ / Future) |
| --- | --- | --- | --- |
| **Platform Skeleton** | **Implemented (Phase 0)** | FastAPI `GET /health`, `config.py`, `db.py` (`connect()`), Vite + React + Tailwind placeholder card, 4 Phase 0 checks. | — |
| **User Authentication** | **Approved Plan (Phase 1 MVP)** | Signup, login, refresh, logout, `/auth/me`, strict per-user ownership isolation (`owner_id`). Admin functionality deferred. See [04_auth_architecture.md](./04_auth_architecture.md). | Per-device `refresh_sessions` revocation, admin oversight, password reset, email verification, OAuth/MFA (if ever needed). |
| **Battery Intelligence** | **Approved Plan (Phase 1 MVP) + Roadmap** | Battery registry CRUD, soft-archive status management, strict cycle-summary CSV ingestion (`1` battery per CSV), observed capacity/SoH/resistance/temperature analytics & degradation charts. | High-frequency telemetry CSVs, validated **SoH & RUL ML estimation**, baseline comparisons, uncertainty bounds, `model_registry` + `health_predictions`. **No model or accuracy exists yet.** |
| **Fleet Intelligence** | **Approved Plan (Phase 1 MVP foundation) + Roadmap** | Basic fleet overview KPIs across the logged-in user's batteries (counts by lifecycle status & chemistry, batteries below configured EOL assumption, recent ingestion status). | Cross-battery comparison, cohort degradation curves, fleet health ranking, multi-battery anomaly detection. |
| **Digital Twin** | **Roadmap (Phase 2+)** | Data foundation only (`batteries` asset metadata + `battery_cycle_summaries` history). | Virtual per-battery state model synchronizing asset specs, observed cycling/telemetry history, lifecycle events (`lifecycle_events`), thermal/aging indicators, and what-if simulation views. |
| **Second-Life Engine** | **Roadmap (Phase 2+)** | Stores configurable `eol_soh_threshold_pct` (default `80%` project assumption) and `lifecycle_status` (`active`, `second_life`, `retired`, `recycled`, `archived`). | Rule-based and/or ML-assisted suitability grading for stationary storage and secondary applications, eligibility thresholds by chemistry, and repurposing recommendations. |
| **Circular Optimizer** | **Roadmap (Phase 2+)** | Lifecycle status tracking foundation on `batteries`. | Decision support across reuse / refurbish / recycle pathways, material/sustainability recovery tracking, lifecycle audit trail (`lifecycle_events`), and end-of-life routing guidance. |
| **Reports & Insights** | **Approved Plan (Phase 1 basic UI) + Roadmap** | Read-only dashboard summaries and ingestion validation error views using **observed** database data only. | Exportable battery, fleet, second-life, and circularity reports (CSV/PDF with CSV formula-injection neutralization), automated insight cards, and scheduled summaries. |

### Explicitly Deferred / Out of Scope for Phase 1 MVP

- Admin dashboard, admin permissions, and multi-tenant organizations/team sharing.
- Real-time BMS / IoT streaming (MQTT, Kafka, WebSockets).
- High-frequency step-level telemetry ingestion (`battery_telemetry_points`).
- Trained SoH/RUL ML inference endpoints and model artifacts.
- Marketplace, pricing, logistics, or blockchain battery passport integrations.
- Email verification, SMTP password reset, OAuth/SSO, and MFA.

### Phase 1 MVP Acceptance Criteria

1. A user can sign up, log in, stay signed in across browser reloads via `HttpOnly` refresh cookie, and log out cleanly.
2. Strict ownership isolation holds everywhere: User A receives `404 Not Found` for any User B battery or ingestion ID.
3. A user can create, list, edit, view, and soft-archive batteries and see lifecycle statuses (with `eol_soh_threshold_pct` clearly labeled as a configurable assumption defaulting to `80%`).
4. A user can upload a valid cycle-summary CSV for one battery and inspect accepted rows and charts. An invalid CSV is **strictly rejected** (`422`) with zero measurement rows persisted and clear, actionable error details saved on the failed job.
5. Re-uploading an identical completed CSV for the same battery is blocked (`409 Conflict`).
6. Dashboard pages show **observed** data from PostgreSQL and clearly label future Digital Twin / ML prediction / Second-Life / Circular Optimizer areas as *planned / not yet available* (never placeholder accuracy numbers).
7. All Phase 1 domain endpoints live under `/api/v1/` and pass automated `pytest` tests (`TestClient` + isolated test database).

---

## 3. Technology Architecture

VoltNexus retains its existing four-pillar stack—**React + Tailwind CSS + FastAPI + PostgreSQL**—as a clean modular monolith. No microservices, Celery/Redis queues, SQLAlchemy/Alembic, or separate time-series databases are introduced.

### Target Phase 1 System Architecture

```mermaid
flowchart LR
    Browser["Browser (React 19 + Vite + Tailwind CSS 4)"]
    Proxy["Vite Dev Proxy (dev same-origin)"]
    API["FastAPI Backend (Python 3.14, /api/v1)"]
    Auth["Auth Service (Argon2id + JWT + HttpOnly Cookie)"]
    Ingest["Strict CSV Validator & Ingestion Service"]
    Pool["psycopg_pool Connection Pool"]
    DB[("PostgreSQL 18.7 (voltnexus_db)")]
    ML["Future Offline ML Pipeline (Phase 2+)"]

    Browser -->|"HTTP / JSON + HttpOnly refresh cookie"| Proxy
    Proxy -->|"Forward /api & /health"| API
    Browser -.->|"Prod: HTTPS via reverse proxy"| API
    API --> Auth
    API --> Ingest
    Auth --> Pool
    Ingest --> Pool
    Pool --> DB
    ML -.->|"Offline validation & training (not built)"| DB
```

### Stack Summary (Existing vs. Minimal Planned Additions)

| Layer | Existing (Implemented in Phase 0) | Minimal Planned Additions (Phase 1+) |
| --- | --- | --- |
| **Frontend** | React `19.3.1`, Vite `8.4.4` (`.jsx`) | `react-router`, lightweight charting library (verify React 19 compatibility), optional icon set. |
| **Styling** | Tailwind CSS `4.3.5` (`@tailwindcss/vite`) | Theme tokens in `src/index.css`; remove unused Vite starter `App.css` and template assets. |
| **FE Lint / Test** | `oxlint 1.98.0` | Vitest + React Testing Library once interactive flows exist. |
| **Backend** | FastAPI `0.168.1`, Uvicorn `0.57.0`, Python `3.14.8` | FastAPI `lifespan`, CORS middleware, custom exception handlers, structured logging, router/service/repository layout. |
| **Database & Driver** | `psycopg[binary] 3.3.10`, PostgreSQL `18.7` | `psycopg_pool` for pooling; **numbered SQL migrations** tracked in `schema_migrations` (**no SQLAlchemy, no Alembic**). |
| **Config & Secrets** | `python-dotenv 1.2.4`, `backend/.env` (gitignored) | Extend `.env.example` with `APP_ENV`, `CORS_ORIGINS`, `JWT_SECRET_KEY`, `ACCESS_TOKEN_TTL_MINUTES`, `REFRESH_TOKEN_TTL_DAYS`, `COOKIE_SECURE`, `MAX_UPLOAD_MB`. |
| **Auth Libraries** | None yet | `pwdlib[argon2]` (or `argon2-cffi`) + `PyJWT` *(verify Python 3.14 wheel availability before installing)*. |
| **CSV / Data** | None yet | Python stdlib `csv`, `io`, `hashlib`, `tempfile` for Phase 1. Later ML scripts (`pandas`/`numpy`/`scikit-learn`/`scipy`) kept isolated from runtime API deps. |
| **Backend Tests** | `test_phase0.py`, `pytest 9.2.0` (undeclared) | `requirements-dev.txt` declaring `pytest` + `httpx`; isolated test DB (`voltnexus_test_db`). |

### Proposed Repository Layout (Target Phase 1 — Not Created Yet)

```text
VoltNexus/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, lifespan, CORS, error handlers, routers
│   │   ├── config.py            # Validated settings
│   │   ├── db.py                # psycopg_pool lifecycle & get_db dependency
│   │   ├── core/                # security.py, errors.py, logging.py
│   │   ├── routers/             # health.py, auth.py, batteries.py, ingestions.py, dashboard.py
│   │   ├── schemas/             # Pydantic request/response models
│   │   ├── repositories/        # Parameterized psycopg 3 SQL queries
│   │   └── services/            # auth_service.py, ingestion_service.py, csv_validator.py
│   ├── migrations/              # 001_init_core.sql + small psycopg migration runner
│   ├── tests/                   # conftest.py, test_config.py, test_auth.py, test_batteries.py, test_ingestion.py
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   ├── .env.example
│   └── .env                     # Local only, gitignored
├── frontend/
│   ├── src/
│   │   ├── api/                 # client.js, auth.js, batteries.js, ingestions.js, dashboard.js
│   │   ├── components/          # Reusable UI & chart components
│   │   ├── context/             # AuthContext.jsx (in-memory access token)
│   │   ├── pages/               # Login, Signup, Dashboard, Batteries, BatteryDetail, UploadCsv
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   ├── .env.example
│   └── vite.config.js           # Dev proxy for /api and /health
├── datasets/                    # Candidate metadata/README only (keep large raw files out of Git)
└── docs/                        # Phase 1A architecture & planning docs
```

### Operational Notes

- **Parameterization rule:** All SQL lives in `repositories/` using `psycopg 3` placeholders (`%s`)—never string interpolation.
- **OneDrive warning (from audit):** The project sits inside OneDrive (`C:\Users\anand\OneDrive\Desktop\VoltNexus`), which can interfere with `.venv/`, `node_modules/`, and `.git/` file locks. Consider relocating the working folder outside OneDrive if sync issues appear.
- **Recent runtime versions:** Verify wheel/peer-dependency support for Python `3.14.8`, React `19.3.1`, Vite `8.4.4`, and Tailwind `4.3.5` before adding new libraries.
- **Deployment path (later):** Single host/container serving `frontend/dist` and reverse-proxying `/api/` to Uvicorn over **HTTPS**, backed by PostgreSQL with TLS and automated `pg_dump` backups.
