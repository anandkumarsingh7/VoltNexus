# VoltNexus Documentation (Phase 1A — Revised)

> **Status notice:** VoltNexus is currently at **Phase 0** (project skeleton only). Everything inside `docs/` is **planning and architecture documentation**—no Phase 1 code, database tables, migrations, authentication, CSV ingestion, dashboard UI, or ML models have been implemented yet.

This revision incorporates the approved **Phase 1A architecture decisions** (lean 5-table Phase 1 core, deferred admin, strict per-user isolation, one cycle-summary CSV per battery with strict validation, numbered SQL migrations on `psycopg 3`, in-memory access tokens + `HttpOnly` refresh cookies, `80%` EOL threshold explicitly flagged as a project assumption, NASA PCoE noted as an unfinalized candidate dataset, and full preservation of the complete VoltNexus module roadmap).

## Implementation Status Legend

| Tag | Meaning |
| --- | --- |
| **Implemented (Phase 0)** | Exists in the repository and was verified in the read-only audit. |
| **Approved Plan (Phase 1 MVP)** | Target scope for the initial usable build. Not implemented yet. |
| **Roadmap (Phase 2+ / Future)** | Preserved part of the complete VoltNexus vision; deferred past Phase 1 MVP. |
| **Deferred / Out of Scope (MVP)** | Explicitly postponed to keep Phase 1 lean and maintainable. |

## Document Index

| File | Topics Covered |
| --- | --- |
| [01_mvp_and_architecture.md](./01_mvp_and_architecture.md) | Complete VoltNexus module roadmap, Phase 1 MVP scope, approved decisions log, and React / Tailwind CSS / FastAPI / PostgreSQL technology architecture. |
| [02_database_schema.md](./02_database_schema.md) | Core entities, ER diagram, lean 5-table Phase 1 PostgreSQL schema (`schema_migrations`, `users`, `batteries`, `ingestion_jobs`, `battery_cycle_summaries`), deferred tables, and numbered SQL migration strategy (`psycopg 3` only). |
| [03_api_plan.md](./03_api_plan.md) | Versioned `/api/v1/` API plan with strict per-user ownership isolation (admin deferred), strict CSV ingestion contract, custom error envelope note, and roadmap endpoints for future modules. |
| [04_auth_architecture.md](./04_auth_architecture.md) | Planned signup/login/refresh/logout flow using Argon2id, short-lived in-memory access JWTs, secure `HttpOnly` refresh cookies, CORS/CSRF/HTTPS requirements, and the `refresh_sessions` deferral trade-off. |
| [05_ingestion_and_ml_data.md](./05_ingestion_and_ml_data.md) | One-battery-per-CSV strict cycle-summary ingestion workflow (extensible for future partial mode), 5-layer validation, NASA PCoE candidate dataset caveats & validation checklist, and SoH/RUL ML-readiness rules. |

## Phase 0 Baseline (Verified Implemented)

From the read-only audit of commit `3f64a72`:

- **Backend:** Python `3.14.8` in `backend/.venv`, FastAPI `0.168.1`, Uvicorn `0.57.0`, `python-dotenv 1.2.4`, `psycopg[binary] 3.3.10`. Single endpoint: `GET /health` (does not query PostgreSQL).
- **Database:** Local **PostgreSQL 18.7** database `voltnexus_db` is reachable via `backend/app/db.py`, currently containing **0 user tables** (only default extension `plpgsql 1.0`).
- **Frontend:** Node `v24.17.0`, React `19.3.1`, Vite `8.4.4`, Tailwind CSS `4.3.5` (`@tailwindcss/vite`), `oxlint 1.98.0`. Single static Phase 0 placeholder page (`frontend/src/App.jsx`).
- **Tests & Quality:** `backend/tests/test_phase0.py` passes (4 checks). `pytest 9.2.0` is installed in `.venv` but not yet declared in `requirements.txt`. `npm run lint` passes with 0 warnings/errors.
- **Folders:** `datasets/` is empty; `docs/` contains these Phase 1A planning documents only.
