# 02 — Core Database Entities & Proposed PostgreSQL Schema

> **Status notice:** The live `voltnexus_db` database (**PostgreSQL 18.7**) currently contains **0 user tables**. Everything in this document is a **PROPOSED blueprint — do NOT apply yet.**

---

## 1. Approved Database Design Decisions

- **Single relational database:** PostgreSQL `18.7` (`voltnexus_db`) using the existing **`psycopg 3`** driver.
- **Migration tool:** **Numbered SQL migration files** (`backend/migrations/001_init_core.sql`, `002_*.sql`, …) tracked by a `schema_migrations` table via a small Python runner. **Do not introduce SQLAlchemy or Alembic.**
- **Lean Phase 1 core (5 tables only):**
  1. `schema_migrations`
  2. `users`
  3. `batteries`
  4. `ingestion_jobs`
  5. `battery_cycle_summaries`
- **Deferred tables (NOT in Phase 1 migrations):** `refresh_sessions`, `lifecycle_events`, `ingestion_row_errors`, `battery_telemetry_points`, `model_registry`, and `health_predictions`. They stay documented below so the full VoltNexus roadmap stays cohesive without bloating Phase 1.
- **Strict per-user isolation:** Every battery and child query filters by `owner_id = current_user.id`. Admin functionality is deferred.
- **Primary keys:** `UUID DEFAULT gen_random_uuid()` for resource entities (`users`, `batteries`, `ingestion_jobs`) so public URLs don't expose sequential row counts; `BIGINT GENERATED ALWAYS AS IDENTITY` for high-row measurement tables (`battery_cycle_summaries`). *(PostgreSQL 18 also provides `uuidv7()` natively if time-ordered UUIDs are wanted later.)*
- **Timestamps & types:** `TIMESTAMPTZ` in UTC everywhere; `NUMERIC` for rated specs/thresholds; `DOUBLE PRECISION` for continuous sensor/cycle measurements.
- **Safe deletion:** Soft-archive batteries (`lifecycle_status = 'archived'`) and use `ON DELETE RESTRICT` on historical measurement links so scientific/audit data isn't silently lost.
- **Configurable EOL assumption:** `eol_soh_threshold_pct` defaults to `80.00` — explicitly a **configurable project assumption, not a universal battery safety standard**.

---

## 2. Core Entities & Relationships

### Phase 1 Core ER Diagram (5 Tables, 4 Domain Entities)

```mermaid
erDiagram
    users ||--o{ batteries : "owns"
    users ||--o{ ingestion_jobs : "uploads"
    batteries ||--o{ ingestion_jobs : "receives cycle CSVs"
    batteries ||--o{ battery_cycle_summaries : "has cycles"
    ingestion_jobs ||--o{ battery_cycle_summaries : "inserts"
```

*(Future roadmap tables—`refresh_sessions`, `lifecycle_events`, `ingestion_row_errors`, `battery_telemetry_points`, `model_registry`, `health_predictions`—attach cleanly to `users`, `batteries`, and `ingestion_jobs` via foreign keys when introduced.)*

### Entity Responsibility Matrix

| Table | Phase | Supports VoltNexus Module(s) | Purpose |
| --- | --- | --- | --- |
| `schema_migrations` | **Phase 1 Core (Infra)** | Foundation | Tracks applied numbered SQL migration files. |
| `users` | **Phase 1 Core** | User Authentication | User accounts, Argon2id password hash, `token_version` for global session invalidation. |
| `batteries` | **Phase 1 Core** | Battery Intelligence, Fleet Intelligence, Digital Twin / Second-Life / Circular foundations | Per-user EV battery/cell registry, specs, configurable EOL assumption, lifecycle status. |
| `ingestion_jobs` | **Phase 1 Core** | Battery Intelligence, Reports & Insights | Audit record for every one-battery CSV upload, SHA-256 dedupe hash, counters, and capped error details (`error_summary` JSONB). |
| `battery_cycle_summaries` | **Phase 1 Core** | Battery Intelligence, Fleet Intelligence, Digital Twin foundation | Cleaned per-cycle measurements (primary source for charts and future SoH/RUL models). |
| `refresh_sessions` | **Deferred** | User Authentication | Promote **only if** per-device refresh revocation or rotation replay detection becomes required. |
| `lifecycle_events` | **Deferred** | Digital Twin, Circular Optimizer | Append-only audit log of inspections, second-life transitions, recycling, and notes. |
| `ingestion_row_errors` | **Deferred** | Battery Intelligence | Promote if error lists outgrow `ingestion_jobs.error_summary` JSONB (e.g., partial mode on very large CSVs). |
| `battery_telemetry_points` | **Roadmap (Phase 2+)** | Battery Intelligence, Digital Twin | High-frequency step/timestamp rows (`V`, `I`, `T`, `SoC`, `Ah`). |
| `model_registry` | **Roadmap (Phase 2+)** | Battery Intelligence (ML) | Metadata & real held-out metrics for future SoH/RUL models. |
| `health_predictions` | **Roadmap (Phase 2+)** | Battery Intelligence (ML), Second-Life Engine | Persisted SoH/RUL predictions kept strictly separate from raw observations. |

---

## 3. Proposed Phase 1 Core PostgreSQL Tables

> **Note:** Reference DDL only — **not executed** against `voltnexus_db`.

### `schema_migrations`

```sql
CREATE TABLE schema_migrations (
    version     VARCHAR(100) PRIMARY KEY, -- e.g., '001_init_core'
    applied_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

### `users`

```sql
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email           VARCHAR(320) NOT NULL,
    password_hash   TEXT NOT NULL,
    full_name       VARCHAR(120) NOT NULL CHECK (char_length(trim(full_name)) >= 1),
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    token_version   INTEGER NOT NULL DEFAULT 0 CHECK (token_version >= 0),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Case-insensitive uniqueness (app also normalizes email to lower/trimmed)
CREATE UNIQUE INDEX uq_users_email_lower ON users (lower(email));
```

- **Why `token_version`?** Lets password changes or `logout-all` perform **global token revocation** immediately **without** adding a `refresh_sessions` table in Phase 1. Per-device session management and refresh-token replay detection are **deferred beyond MVP** (see [04_auth_architecture.md](./04_auth_architecture.md)).
- **No `role` column in Phase 1:** Admin functionality is deferred; add `role` in a later migration when admin features are actually built.

### `batteries`

```sql
CREATE TABLE batteries (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id                UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    battery_code            VARCHAR(64) NOT NULL, -- User-facing serial/asset ID
    name                    VARCHAR(120),
    asset_level             VARCHAR(16) NOT NULL DEFAULT 'pack'
                            CHECK (asset_level IN ('cell', 'module', 'pack')),
    chemistry               VARCHAR(32) NOT NULL
                            CHECK (chemistry IN ('LFP', 'NMC', 'NCA', 'LMO', 'LTO', 'Na-ion', 'other')),
    manufacturer            VARCHAR(100),
    model_name              VARCHAR(100),
    nominal_capacity_ah     NUMERIC(10, 3) NOT NULL CHECK (nominal_capacity_ah > 0),
    nominal_voltage_v       NUMERIC(8, 3) NOT NULL CHECK (nominal_voltage_v > 0),
    rated_energy_kwh        NUMERIC(10, 3) CHECK (rated_energy_kwh IS NULL OR rated_energy_kwh > 0),
    -- Default 80.00% is a configurable project assumption, NOT a universal safety standard.
    eol_soh_threshold_pct   NUMERIC(5, 2) NOT NULL DEFAULT 80.00
                            CHECK (eol_soh_threshold_pct > 0 AND eol_soh_threshold_pct <= 100),
    lifecycle_status        VARCHAR(24) NOT NULL DEFAULT 'active'
                            CHECK (lifecycle_status IN ('active', 'second_life', 'retired', 'recycled', 'archived')),
    commissioned_date       DATE,
    notes                   TEXT,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_batteries_owner_code UNIQUE (owner_id, battery_code)
);

CREATE INDEX idx_batteries_owner_status ON batteries (owner_id, lifecycle_status);
```

- **Notes:**
  - `asset_level` distinguishes lab single cells (e.g., `cell`, like NASA PCoE 18650 candidates) from EV modules/packs (`pack`).
  - `uq_batteries_owner_code` keeps codes unique per user without leaking other users' battery codes.

### `ingestion_jobs`

```sql
CREATE TABLE ingestion_jobs (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    battery_id          UUID NOT NULL REFERENCES batteries(id) ON DELETE RESTRICT,
    uploaded_by         UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    dataset_type        VARCHAR(24) NOT NULL DEFAULT 'cycle_summary'
                        CHECK (dataset_type IN ('cycle_summary', 'telemetry')),
    ingestion_mode      VARCHAR(16) NOT NULL DEFAULT 'strict'
                        CHECK (ingestion_mode IN ('strict', 'partial')), -- Phase 1 enables 'strict' only
    schema_version      VARCHAR(16) NOT NULL DEFAULT '1.0',
    original_filename   VARCHAR(255) NOT NULL, -- Metadata only; never used as disk path
    file_size_bytes     BIGINT NOT NULL CHECK (file_size_bytes > 0),
    file_sha256         CHAR(64) NOT NULL,
    status              VARCHAR(32) NOT NULL DEFAULT 'validating'
                        CHECK (status IN ('validating', 'completed', 'completed_with_errors', 'failed')),
    row_count_total     INTEGER NOT NULL DEFAULT 0 CHECK (row_count_total >= 0),
    row_count_valid     INTEGER NOT NULL DEFAULT 0 CHECK (row_count_valid >= 0),
    row_count_rejected  INTEGER NOT NULL DEFAULT 0 CHECK (row_count_rejected >= 0),
    -- Stores mapped_columns, warning_counts, capped row error list (e.g. first 100), errors_truncated flag
    error_summary       JSONB NOT NULL DEFAULT '{}'::jsonb,
    completed_at        TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (row_count_valid + row_count_rejected <= row_count_total)
);

-- Prevents accidental duplicate upload of the exact same accepted CSV to the same battery.
-- Failed strict uploads are excluded so users can fix errors and retry.
CREATE UNIQUE INDEX uq_ingestion_battery_sha_completed
    ON ingestion_jobs (battery_id, dataset_type, file_sha256)
    WHERE status IN ('completed', 'completed_with_errors');

CREATE INDEX idx_ingestion_jobs_battery_created
    ON ingestion_jobs (battery_id, created_at DESC);
CREATE INDEX idx_ingestion_jobs_uploader
    ON ingestion_jobs (uploaded_by, created_at DESC);
```

- **Extensibility note:** Keeping `ingestion_mode` (`'strict'` enforced by API in Phase 1) and `'completed_with_errors'` / `'telemetry'` in the `CHECK` constraints lets future phases add partial ingestion and telemetry uploads **without** breaking `ingestion_jobs`.

### `battery_cycle_summaries`

```sql
CREATE TABLE battery_cycle_summaries (
    id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    battery_id              UUID NOT NULL REFERENCES batteries(id) ON DELETE RESTRICT,
    ingestion_job_id        UUID NOT NULL REFERENCES ingestion_jobs(id) ON DELETE RESTRICT,
    cycle_number            INTEGER NOT NULL CHECK (cycle_number >= 0),
    recorded_at             TIMESTAMPTZ,
    charge_capacity_ah      DOUBLE PRECISION CHECK (charge_capacity_ah IS NULL OR charge_capacity_ah >= 0),
    discharge_capacity_ah   DOUBLE PRECISION CHECK (discharge_capacity_ah IS NULL OR discharge_capacity_ah >= 0),
    soh_observed_pct        DOUBLE PRECISION CHECK (soh_observed_pct IS NULL OR (soh_observed_pct >= 0 AND soh_observed_pct <= 125)),
    soh_source              VARCHAR(24) NOT NULL DEFAULT 'derived_capacity'
                            CHECK (soh_source IN ('reported', 'derived_capacity')),
    internal_resistance_ohm DOUBLE PRECISION CHECK (internal_resistance_ohm IS NULL OR internal_resistance_ohm >= 0),
    avg_voltage_v           DOUBLE PRECISION CHECK (avg_voltage_v IS NULL OR avg_voltage_v >= 0),
    min_voltage_v           DOUBLE PRECISION CHECK (min_voltage_v IS NULL OR min_voltage_v >= 0),
    max_voltage_v           DOUBLE PRECISION CHECK (max_voltage_v IS NULL OR max_voltage_v >= 0),
    avg_temp_c              DOUBLE PRECISION CHECK (avg_temp_c IS NULL OR (avg_temp_c >= -60 AND avg_temp_c <= 150)),
    max_temp_c              DOUBLE PRECISION CHECK (max_temp_c IS NULL OR (max_temp_c >= -60 AND max_temp_c <= 150)),
    c_rate_charge           DOUBLE PRECISION CHECK (c_rate_charge IS NULL OR c_rate_charge >= 0),
    c_rate_discharge        DOUBLE PRECISION CHECK (c_rate_discharge IS NULL OR c_rate_discharge >= 0),
    energy_throughput_kwh   DOUBLE PRECISION CHECK (energy_throughput_kwh IS NULL OR energy_throughput_kwh >= 0),
    quality_flags           TEXT[] NOT NULL DEFAULT '{}', -- e.g., {'capacity_rebound', 'high_c_rate'}
    created_at              TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_cycle_battery_number UNIQUE (battery_id, cycle_number),
    CONSTRAINT chk_voltage_order CHECK (
        min_voltage_v IS NULL OR max_voltage_v IS NULL OR min_voltage_v <= max_voltage_v
    ),
    CONSTRAINT chk_voltage_avg_min CHECK (
        avg_voltage_v IS NULL OR min_voltage_v IS NULL OR avg_voltage_v >= min_voltage_v
    ),
    CONSTRAINT chk_voltage_avg_max CHECK (
        avg_voltage_v IS NULL OR max_voltage_v IS NULL OR avg_voltage_v <= max_voltage_v
    ),
    CONSTRAINT chk_temp_order CHECK (
        avg_temp_c IS NULL OR max_temp_c IS NULL OR avg_temp_c <= max_temp_c
    ),
    CONSTRAINT chk_has_primary_metric CHECK (
        discharge_capacity_ah IS NOT NULL OR soh_observed_pct IS NOT NULL
    )
);

CREATE INDEX idx_cycle_summaries_battery_time
    ON battery_cycle_summaries (battery_id, recorded_at)
    WHERE recorded_at IS NOT NULL;
```

- **Fix applied in this revision:** Split `chk_voltage_avg` into `chk_voltage_avg_min` and `chk_voltage_avg_max` so ordering is enforced even when only one bound (`min_voltage_v` or `max_voltage_v`) is provided.
- **Note on `soh_observed_pct <= 125`:** Allows minor >100% fresh-cell variance observed in lab datasets without silently rejecting valid rows; validator warns above `105%`.

---

## 4. Deferred & Roadmap Tables (NOT Created in Phase 1)

Add these via later numbered SQL migrations only when each capability enters active implementation:

| Deferred Table | Planned Trigger to Introduce | Key Columns Summary |
| --- | --- | --- |
| `refresh_sessions` | If per-device refresh revocation or rotation replay detection becomes required | `id`, `user_id` FK, `token_hash` UNIQUE, `expires_at`, `revoked_at`, `replaced_by_id` |
| `lifecycle_events` | Digital Twin / Circular Optimizer phase (full transition audit log) | `id`, `battery_id` FK, `recorded_by` FK, `event_type`, `from_status`, `to_status`, `event_time`, `summary`, `details` JSONB |
| `ingestion_row_errors` | If partial ingestion is enabled or CSV error reports exceed JSONB comfort limits | `id` BIGINT, `ingestion_job_id` FK (`ON DELETE CASCADE`), `row_number`, `field_name`, `error_code`, `error_message`, `raw_value_snippet` |
| `battery_telemetry_points` | When high-frequency time-series CSV ingestion is added | `id` BIGINT, `battery_id` FK, `ingestion_job_id` FK, `recorded_at`, `cycle_number`, `step_phase`, `voltage_v`, `current_a`, `temperature_c`, `soc_pct`, `capacity_ah` |
| `model_registry` | When SoH / RUL ML models are actually trained and validated | `id`, `name`, `version`, `target` (`soh`/`rul`), `algorithm`, `feature_schema_version`, `supported_chemistries`, `training_dataset_ref`, `eval_metrics` JSONB (`NULL` until evaluated), `artifact_path`, `status` |
| `health_predictions` | Alongside `model_registry` | `id`, `battery_id` FK, `model_version_id` FK, `based_on_cycle`, `eol_threshold_pct`, `predicted_soh_pct`, `predicted_rul_cycles`, `rul_lower_cycles`, `rul_upper_cycles`, `input_summary` JSONB, `predicted_at` |

---

## 5. Planned Migration & Maintenance Workflow

- Store SQL files sequentially in `backend/migrations/` (e.g., `001_init_core.sql`).
- Small Python runner using `psycopg 3`: reads sorted `.sql` files, skips versions already in `schema_migrations`, executes each pending migration inside a transaction, and records its `version`.
- Use a shared `set_updated_at()` trigger on `users` and `batteries` so `updated_at` never goes stale.
- Back up with `pg_dump` before applying destructive migrations once real data exists.
