-- VoltNexus Phase 1B Milestone 2: Core Phase 1 database schema.
-- Executed transactionally by backend/migrations/migrate.py (no explicit BEGIN/COMMIT).
-- Creates the 4 approved domain tables plus shared updated_at triggers.
-- The 5th core table (schema_migrations) is bootstrapped by migrate.py.
-- Deferred tables (refresh_sessions, lifecycle_events, ingestion_row_errors,
-- battery_telemetry_points, model_registry, health_predictions) are NOT created here.

CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$;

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

CREATE UNIQUE INDEX uq_users_email_lower ON users (lower(email));

CREATE TRIGGER trg_users_set_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW
    EXECUTE FUNCTION set_updated_at();

CREATE TABLE batteries (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id                UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    battery_code            VARCHAR(64) NOT NULL,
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

CREATE TRIGGER trg_batteries_set_updated_at
    BEFORE UPDATE ON batteries
    FOR EACH ROW
    EXECUTE FUNCTION set_updated_at();

CREATE TABLE ingestion_jobs (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    battery_id          UUID NOT NULL REFERENCES batteries(id) ON DELETE RESTRICT,
    uploaded_by         UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    dataset_type        VARCHAR(24) NOT NULL DEFAULT 'cycle_summary'
                        CHECK (dataset_type IN ('cycle_summary', 'telemetry')),
    ingestion_mode      VARCHAR(16) NOT NULL DEFAULT 'strict'
                        CHECK (ingestion_mode IN ('strict', 'partial')),
    schema_version      VARCHAR(16) NOT NULL DEFAULT '1.0',
    original_filename   VARCHAR(255) NOT NULL,
    file_size_bytes     BIGINT NOT NULL CHECK (file_size_bytes > 0),
    file_sha256         CHAR(64) NOT NULL,
    status              VARCHAR(32) NOT NULL DEFAULT 'validating'
                        CHECK (status IN ('validating', 'completed', 'completed_with_errors', 'failed')),
    row_count_total     INTEGER NOT NULL DEFAULT 0 CHECK (row_count_total >= 0),
    row_count_valid     INTEGER NOT NULL DEFAULT 0 CHECK (row_count_valid >= 0),
    row_count_rejected  INTEGER NOT NULL DEFAULT 0 CHECK (row_count_rejected >= 0),
    error_summary       JSONB NOT NULL DEFAULT '{}'::jsonb,
    completed_at        TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (row_count_valid + row_count_rejected <= row_count_total)
);

CREATE UNIQUE INDEX uq_ingestion_battery_sha_completed
    ON ingestion_jobs (battery_id, dataset_type, file_sha256)
    WHERE status IN ('completed', 'completed_with_errors');

CREATE INDEX idx_ingestion_jobs_battery_created
    ON ingestion_jobs (battery_id, created_at DESC);
CREATE INDEX idx_ingestion_jobs_uploader
    ON ingestion_jobs (uploaded_by, created_at DESC);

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
    quality_flags           TEXT[] NOT NULL DEFAULT '{}',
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
