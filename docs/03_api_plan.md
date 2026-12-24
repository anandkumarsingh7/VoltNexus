# 03 — Versioned API Endpoint Plan (`/api/v1/`)

> **Status notice:** Only `GET /health` is **Implemented (Phase 0)**. Every `/api/v1/*` route and `GET /health/ready` below is **Planned** and not yet implemented.

---

## 1. Conventions

- **Versioning:** All domain routes live under `/api/v1/`. Unversioned `GET /health` stays for Phase 0 test compatibility and liveness checks.
- **Format:** JSON (`snake_case`) matching Python/FastAPI and PostgreSQL; CSV uploads use `multipart/form-data`. UUID strings for IDs; ISO-8601 UTC timestamps.
- **Strict per-user ownership isolation (admin deferred):** Every protected endpoint derives `owner_id` from the verified access token (`sub`). Requesting a resource owned by another user returns **`404 Not Found`** (not `403`, to avoid confirming existence). No admin routes exist in Phase 1.
- **Pagination:** `limit` (default `50`, max `200`) and `offset` (default `0`):
  ```json
  { "items": [], "total": 0, "limit": 50, "offset": 0 }
  ```
- **Error Envelope:** Add lightweight custom FastAPI exception handlers so validation, HTTP, and unexpected errors return a consistent shape (instead of FastAPI's default `{ "detail": ... }`):
  ```json
  {
    "error": {
      "code": "csv_validation_failed",
      "message": "Upload rejected under strict validation: 2 invalid rows found.",
      "details": []
    }
  }
  ```
  *(Optional `request_id` can be added later if request-tracing middleware is introduced.)*
- **Key HTTP Statuses:** `200`, `201`, `204`, `400`, `401`, `404`, `409` (duplicate email, battery code, or completed file SHA-256), `413` (file too large), `415` (unsupported media type), `422` (schema/strict CSV validation failure), `429` (rate limit, when added), `500`, `503` (DB unreachable).

---

## 2. Health & System Endpoints

| Method | Path | Auth | Status | Purpose |
| --- | --- | --- | --- | --- |
| `GET` | `/health` | Public | **Implemented (Phase 0)** | Lightweight liveness check (Phase 0 currently returns DB `host`/`port`/`name` and `credentials_configured`; restrict internal host/port outside local dev). |
| `GET` | `/health/ready` | Public | **Planned (Phase 1)** | Readiness check running `SELECT 1` via `psycopg_pool`; returns `200` when reachable, `503` otherwise (no credentials or stack traces). |

---

## 3. User Authentication Endpoints (`/api/v1/auth`) — Planned (Phase 1)

| Method | Path | Auth | Purpose | Key Statuses |
| --- | --- | --- | --- | --- |
| `POST` | `/api/v1/auth/signup` | Public | Create user account, normalize email, hash password with Argon2id. | `201`, `409`, `422` |
| `POST` | `/api/v1/auth/login` | Public | Verify credentials, return short-lived access token in body, set `HttpOnly` refresh cookie. | `200`, `401` (generic) |
| `POST` | `/api/v1/auth/refresh` | Refresh cookie + CSRF check | Verify refresh cookie & `token_version`, return new access token (and optionally re-issue cookie). | `200`, `401` |
| `POST` | `/api/v1/auth/logout` | Refresh cookie + CSRF check | Clear `HttpOnly` refresh cookie (client drops in-memory access token). | `204` |
| `POST` | `/api/v1/auth/logout-all` | User (Access token) | Increment `users.token_version` and clear refresh cookie to invalidate all issued refresh cookies globally. | `204`, `401` |
| `GET` | `/api/v1/auth/me` | User | Return profile (`id`, `email`, `full_name`, `created_at`). Never returns `password_hash`. | `200`, `401` |

---

## 4. Battery Registry Endpoints (`/api/v1/batteries`) — Planned (Phase 1)

*Scope note: `lifecycle_events` history table is deferred, so `lifecycle_status` updates directly via `PATCH` in Phase 1 (with `DELETE` soft-archiving to `'archived'`).*

| Method | Path | Auth | Purpose | Key Query / Body Notes |
| --- | --- | --- | --- | --- |
| `POST` | `/api/v1/batteries` | User | Register a new battery/cell (`owner_id = current_user.id`). | `battery_code`, `asset_level`, `chemistry`, `nominal_capacity_ah`, `nominal_voltage_v`, optional `eol_soh_threshold_pct` (defaults to `80.00` — **project assumption, not a universal safety standard**). Returns `201` or `409`. |
| `GET` | `/api/v1/batteries` | User | List **only** current user's batteries. | Filters: `lifecycle_status`, `chemistry`, `search`, `limit`, `offset`. |
| `GET` | `/api/v1/batteries/{battery_id}` | Owner | Retrieve metadata + latest observed stats (cycle count, latest observed SoH, latest ingestion). | `200` or `404`. |
| `PATCH` | `/api/v1/batteries/{battery_id}` | Owner | Update editable fields (`name`, `manufacturer`, `model_name`, `eol_soh_threshold_pct`, `lifecycle_status`, `notes`). | Validated against allowed `lifecycle_status` values. |
| `DELETE` | `/api/v1/batteries/{battery_id}` | Owner | Soft-archive (`lifecycle_status = 'archived'`); preserves historical measurements. | Returns `204` or `404`. |

---

## 5. CSV Ingestion Endpoints — Planned (Phase 1)

| Method | Path | Auth | Purpose | Key Notes |
| --- | --- | --- | --- | --- |
| `POST` | `/api/v1/batteries/{battery_id}/ingestions` | Owner | Upload **one cycle-summary CSV** for this battery (`multipart/form-data`: `file`). | Strict validation only in Phase 1. Rejects invalid files (`400`/`413`/`415`), duplicate completed SHA-256 (`409`), or schema/row errors (`422` with rollback of measurements + saved `failed` job & actionable errors). Valid upload returns `201`. |
| `GET` | `/api/v1/ingestions` | User | List ingestion jobs for current user's batteries. | Filters: `battery_id`, `status`, `limit`, `offset`. |
| `GET` | `/api/v1/ingestions/{job_id}` | Owner | Fetch ingestion job summary, counters, mapped columns, and capped `error_summary.errors` list. | Includes `errors_truncated` flag. |
| `GET` | `/api/v1/ingestions/schema` | User | Return canonical cycle-summary CSV columns, accepted aliases, units, and sample header row for UI guidance. | `dataset_type=cycle_summary` only in Phase 1. |

### Illustrative Strict Failure Response (`422 Unprocessable Entity` — Planned)

```json
{
  "error": {
    "code": "csv_validation_failed",
    "message": "Strict validation failed: 2 errors found. No cycle rows were saved.",
    "details": {
      "job_id": "8c5d9b2e-0000-4000-8000-000000000001",
      "status": "failed",
      "row_count_total": 120,
      "row_count_valid": 0,
      "row_count_rejected": 2,
      "errors_truncated": false,
      "errors": [
        {
          "row_number": 14,
          "field_name": "discharge_capacity_ah",
          "error_code": "negative_value",
          "error_message": "Value must be >= 0 Ah.",
          "raw_value_snippet": "-0.42"
        },
        {
          "row_number": 42,
          "field_name": "cycle_number",
          "error_code": "duplicate_cycle",
          "error_message": "cycle_number 40 already appears earlier in this file.",
          "raw_value_snippet": "40"
        }
      ]
    }
  }
}
```

---

## 6. Observed Data & Basic Dashboard Endpoints — Planned (Phase 1)

| Method | Path | Auth | Purpose | Query Parameters |
| --- | --- | --- | --- | --- |
| `GET` | `/api/v1/batteries/{battery_id}/cycles` | Owner | Ordered cycle summary rows for charts/tables. | `cycle_from`, `cycle_to`, `limit`, `offset`. |
| `GET` | `/api/v1/batteries/{battery_id}/summary` | Owner | Observed KPIs: total cycles, first/latest discharge capacity, latest observed SoH, min/max temp, capacity fade %, gap to battery's configured `eol_soh_threshold_pct` *(assumption)*, ML-readiness note. | Read-only SQL aggregation. |
| `GET` | `/api/v1/dashboard/overview` | User | Basic Fleet Intelligence summary scoped strictly to current user: counts by `lifecycle_status` & `chemistry`, batteries below configured EOL assumption, recent ingestion jobs, warning counts. | None required. |

---

## 7. Roadmap Endpoints (Phase 2+ — Do Not Implement Yet)

> Do **not** expose fake or hardcoded responses for these routes. Keep them unmounted (or explicit `501 Not Implemented`) until their backing engines exist.

| VoltNexus Module | Planned Path(s) | Purpose |
| --- | --- | --- |
| **Battery Intelligence (Telemetry & ML)** | `GET /api/v1/batteries/{id}/telemetry`, `GET /api/v1/models`, `POST/GET /api/v1/batteries/{id}/predictions` | High-frequency telemetry browsing, real model metadata & held-out metrics, SoH/RUL inference & history. |
| **Battery Intelligence (Ingestion)** | `GET /api/v1/ingestions/{job_id}/errors` (with `ingestion_row_errors`), `mode=partial` | Paginated row-error table and optional partial ingestion. |
| **Digital Twin** | `GET /api/v1/batteries/{id}/digital-twin`, `POST /api/v1/batteries/{id}/simulations` | Consolidated virtual asset snapshot and future aging/thermal simulation scenarios. |
| **Fleet Intelligence (Advanced)** | `GET /api/v1/fleet/cohorts`, `GET /api/v1/fleet/alerts` | Cross-battery ranking, cohort degradation comparison, anomaly alerts. |
| **Second-Life Engine** | `GET /api/v1/batteries/{id}/second-life-assessment` | Rule-based/ML suitability screening for stationary/second-life use (clearly surfacing threshold assumptions). |
| **Circular Optimizer** | `GET/POST /api/v1/batteries/{id}/lifecycle-events`, `GET /api/v1/batteries/{id}/circular-options` | Auditable lifecycle history (`lifecycle_events`) and reuse/refurbish/recycle pathway guidance. |
| **Reports & Insights** | `GET /api/v1/reports/fleet`, `GET /api/v1/batteries/{id}/export` | Structured CSV/PDF exports (with CSV formula-injection neutralization) and insight summaries. |
| **Auth / Admin (Deferred)** | `POST /api/v1/models`, admin read/oversight routes | Added only after MVP user flows are complete. |

---

## 8. OpenAPI Documentation

FastAPI auto-generates `/docs` and `/openapi.json`. Keep enabled in local development; disable or gate in `APP_ENV=production`.
