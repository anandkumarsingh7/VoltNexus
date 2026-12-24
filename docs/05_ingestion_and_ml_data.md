# 05 — Battery CSV Ingestion Workflow & Dataset Strategy (SoH / RUL)

> **Status notice:** CSV ingestion code, dataset files, and SoH/RUL models are **Planned** and **not implemented yet**. `datasets/` is currently empty. **No model accuracy or benchmark performance exists or is claimed.**

---

## 1. Approved Phase 1 CSV Ingestion Design

- **One battery per CSV:** `POST /api/v1/batteries/{battery_id}/ingestions` uploads data for **one** user-owned battery.
- **Cycle-summary CSVs first:** Phase 1 accepts `dataset_type = "cycle_summary"` only. High-frequency step-level telemetry CSVs (`"telemetry"`) are deferred to Phase 2+.
- **Strict validation as default (and only active Phase 1 mode):**
  - Every upload is validated completely before committing cycle rows.
  - **If any file, schema, or row error occurs:** roll back all measurement inserts (0 rows saved to `battery_cycle_summaries`), save the `ingestion_jobs` audit record with `status = 'failed'`, `row_count_valid = 0`, `row_count_rejected = <count>`, and store capped actionable errors (e.g., first `100` errors + `errors_truncated` flag) inside `ingestion_jobs.error_summary` JSONB. Return HTTP **`422 Unprocessable Entity`** with those exact details.
  - **If all rows pass:** commit all cycle rows and mark `ingestion_jobs.status = 'completed'` inside **one atomic DB transaction**; return HTTP **`201 Created`**.
- **Designed for future partial ingestion:** `ingestion_jobs.ingestion_mode` (`'strict' | 'partial'`), status `'completed_with_errors'`, and the row-level validator return structure (collecting valid rows + structured errors cleanly instead of crashing on the first error) allow adding `partial` mode and an `ingestion_row_errors` table later without breaking the schema or API contract.
- **Synchronous streaming execution:** Process uploads synchronously inside FastAPI up to a configurable MVP cap (e.g., **`MAX_UPLOAD_MB=10`**, max **`100,000` rows**). No Celery/Redis queue needed for Phase 1.

### Strict Ingestion Flowchart

```mermaid
flowchart TD
    Upload["POST /batteries/{id}/ingestions (multipart CSV)"]
    Auth["Verify access token + strict owner_id check (401/404)"]
    FileCheck["File checks: .csv ext, size <= MAX_UPLOAD_MB, UTF-8/BOM, non-empty, no null bytes"]
    Hash["Compute SHA-256 + check duplicate completed job (409)"]
    Header["Parse header, normalize aliases, verify required columns & units"]
    RowLoop["Validate EVERY row: types, finite values, bounds, cross-column, duplicate cycles"]
    AllValid{"0 errors and >= 1 row?"}
    SaveOk["Single DB transaction: INSERT ingestion_jobs (completed) + batch INSERT cycles"]
    SaveFail["Save failed ingestion_jobs row with capped errors in error_summary JSONB (0 cycles inserted)"]
    ResOk["Return 201 job summary"]
    ResFail["Return 422 actionable error details"]
    Cleanup["Delete temp file (finally block)"]

    Upload --> Auth --> FileCheck --> Hash --> Header
    Header -->|"schema invalid"| SaveFail
    Header -->|"schema ok"| RowLoop --> AllValid
    AllValid -->|"yes"| SaveOk --> ResOk --> Cleanup
    AllValid -->|"no"| SaveFail --> ResFail --> Cleanup
```

### Operational Safeguards

- **Safe filename handling:** Strip path separators/control chars and store `original_filename` strictly as metadata. Write any temp file to a server-generated UUID path outside static web folders and delete in a `finally` block.
- **Encoding & dialect:** Support `utf-8-sig` (Excel BOM) and UTF-8 with `,` delimiter. Reject binary files / null bytes.
- **Duplicate handling:**
  - Same SHA-256 already `completed` for the same battery → **`409 Conflict`**.
  - Previously `failed` strict uploads do **not** block retries after the user fixes their CSV.
  - Duplicate `cycle_number` (within the file or already stored in DB for that battery) → row error `duplicate_cycle` (never silently overwrites history).
- **No silent mutations:** Never replace missing/invalid cells with `0` or interpolated guesses.
- **Batch inserts:** Use `psycopg 3` `cursor.copy()` or batched `executemany()` inside one transaction.
- **Future export safety:** Neutralize values beginning with `=`, `+`, `-`, `@`, `\t`, or `\r` when generating downloadable CSV reports (Reports & Insights phase).

---

## 2. Core Concepts: SoH, EOL & RUL

| Term | Standard Definition | Important Caveat |
| --- | --- | --- |
| **SoH (State of Health)** | Typically capacity ratio: `SoH (%) = (Q_discharge_current / Q_nominal_rated) × 100`. | Sensitive to discharge protocol (C-rate, cutoff voltage, temperature) and accurate `nominal_capacity_ah`. |
| **EOL (End of Life)** | Configurable SoH threshold marking end of first life. **VoltNexus defaults to `80%` as a configurable project assumption—NOT a universal battery safety standard.** | Actual retirement/safety thresholds vary by chemistry, OEM warranty, application, thermal/impedance behavior, and regulations. |
| **RUL (Remaining Useful Life)** | Remaining cycles from cycle *t* until SoH reaches the configured EOL threshold: `RUL(t) = cycle_EOL - t`. | Only truly known for run-to-failure cells that already crossed EOL; censored batteries stopping above EOL must **not** be naively labeled `last_cycle - t`. |

---

## 3. Initial Candidate Dataset: NASA PCoE *(Not Finalized)*

**NASA PCoE (Prognostics Center of Excellence)** Li-ion Battery Aging Dataset is the **initial candidate** for prototyping ingestion schemas and future SoH/RUL research. **It is NOT finalized, downloaded into `datasets/`, or verified yet.**

### Required Validation Checklist Before Finalizing NASA PCoE (or Any Candidate)

- [ ] **Format inspection:** Original NASA PCoE releases use MATLAB (`.mat`) archives rather than ready-made CSVs. Confirm exact source files and whether a reproducible conversion script is required (do not rely on unverified third-party CSV mirrors without checking provenance).
- [ ] **Schema & unit mapping:** Verify exact fields (charge/discharge/impedance records, cycle numbering rules, capacity units, temperature/voltage/current units, timestamps, sign conventions).
- [ ] **Data quality check:** Inspect missing cycles, partial discharges, capacity regeneration spikes, sensor dropouts, and whether cells reach the configured `80%` assumption (or a dataset-specific EOL cutoff).
- [ ] **License & attribution:** Verify redistribution/citation terms and document provenance in `datasets/README.md` (keep large raw files out of Git).
- [ ] **EV domain suitability caveat:** NASA PCoE consists of small lab **18650 cells** cycled under controlled laboratory conditions—*not* full EV traction packs under real-world driving loads. Any future models trained on it must explicitly state that limitation and **must not** claim validated real-world EV fleet accuracy.

---

## 4. Dataset Schema Requirements

### 4.1 Phase 1 Primary Schema: Cycle-Summary CSV (`dataset_type = "cycle_summary"`, `schema_version = "1.0"`)

One row = **one completed cycle** for the target `battery_id`.

| Canonical Column | Required? | Unit / Type | Planned Aliases | Bounds / Rules |
| --- | --- | --- | --- | --- |
| `cycle_number` | **Yes** | integer | `cycle`, `cycle_id`, `cycle_idx` | `>= 0`; unique within file & DB for battery |
| `discharge_capacity_ah` | **Conditional\*** | Ah (float) | `q_discharge_ah`, `discharge_cap_ah`, `cap_dis_ah` | `>= 0`; warn if `> 1.25 × nominal_capacity_ah` |
| `soh_observed_pct` | **Conditional\*** | % (float) | `soh`, `soh_pct`, `state_of_health` | `0–125`; warn if `> 105` |
| `recorded_at` | Optional | ISO-8601 UTC | `timestamp`, `date`, `cycle_end_time` | Valid timestamp; warn if out of order |
| `charge_capacity_ah` | Optional | Ah (float) | `q_charge_ah`, `charge_cap_ah`, `cap_chg_ah` | `>= 0` |
| `internal_resistance_ohm` | Optional | Ω (float) | `ir_ohm`, `dcir_ohm`, `r_int` | `>= 0` *(never silently map `mOhm` → `ohm`)* |
| `avg_voltage_v` | Optional | V (float) | `mean_voltage_v`, `v_avg` | `>= 0`; `>= min_voltage_v` & `<= max_voltage_v` when present |
| `min_voltage_v` | Optional | V (float) | `v_min` | `>= 0`; `<= max_voltage_v` |
| `max_voltage_v` | Optional | V (float) | `v_max` | `>= 0`; `>= min_voltage_v` |
| `avg_temp_c` | Optional | °C (float) | `mean_temp_c`, `temp_c`, `temperature_c` | `-60` to `150`; `<= max_temp_c` |
| `max_temp_c` | Optional | °C (float) | `temp_max_c` | `-60` to `150`; `>= avg_temp_c` |
| `c_rate_charge` | Optional | C (float) | `chg_c_rate` | `>= 0`; warn if `> 10` |
| `c_rate_discharge` | Optional | C (float) | `dis_c_rate` | `>= 0`; warn if `> 10` |
| `energy_throughput_kwh` | Optional | kWh (float) | `energy_kwh`, `throughput_kwh` | `>= 0` |

*\*At least one of `discharge_capacity_ah` or `soh_observed_pct` must be present and non-null on every row. When only `discharge_capacity_ah` is provided, backend computes `soh_observed_pct = (discharge_capacity_ah / battery.nominal_capacity_ah) × 100` (`soh_source = 'derived_capacity'`).*

### 4.2 Future Phase 2+ Schema: High-Frequency Telemetry CSV (`dataset_type = "telemetry"`)

Deferred past Phase 1. Planned core columns: `recorded_at` (required UTC), `voltage_v` (required), `current_a` (required, explicit sign convention documented), `temperature_c`, `cycle_number`, `soc_pct` (`0–100`), `capacity_ah`, and `step_phase` (`charge`/`discharge`/`rest`/`unknown`).

---

## 5. Multi-Layer Validation Strategy

| Layer | Checks Performed | Strict Phase 1 Action |
| --- | --- | --- |
| **1. File-level** | `.csv` extension, `<= MAX_UPLOAD_MB`, non-empty, no null bytes, valid UTF-8 / UTF-8-SIG, parseable CSV header. | Reject immediately (`400`/`413`/`415`). |
| **2. Schema-level** | Normalize header whitespace/case, block duplicate headers, map known aliases, confirm required columns, flag unit-mismatch hints (e.g. `mohm`). | Fail job (`422`), zero cycle rows inserted. |
| **3. Row-level** | Strict type parsing, reject `NaN`/`Inf`/`-Inf`, require primary metric, enforce physical bounds matching PostgreSQL `CHECK` constraints. | Record structured error, fail job & roll back (`422`). |
| **4. Cross-column & temporal** | `min_voltage <= avg_voltage <= max_voltage`, `avg_temp <= max_temp`, duplicate `(battery_id, cycle_number)`, non-monotonic timestamps, coulombic efficiency anomaly (`discharge_cap / charge_cap > 1.05`). | Hard constraint / duplicate → fail job (`422`); plausibility anomaly → warning in `quality_flags` & `error_summary.warning_counts`. |
| **5. Physical degradation warnings** | Capacity rebound spikes (real Li-ion rest phenomenon), sharp temperature jumps, stuck/flat sensor values. | Accept row with `quality_flags` tag for analyst/ML review; never silently delete. |

---

## 6. ML-Readiness Rules for Future SoH & RUL Estimation

1. **Group split by `battery_id` only:** Split train / validation / test strictly across separate batteries. Never randomly split cycles from the same cell across train and test.
2. **Temporal causality (no leakage):** Features for predicting SoH/RUL at cycle *t* may use **only** data from cycles `<= t` (no future capacity, total cycle life, or full-curve smoothing). Fit scalers on training batteries only.
3. **Handle right-censored batteries properly:** Do not assign naive RUL labels to batteries that have not reached the configured EOL threshold.
4. **Domain shift transparency:** Clearly separate lab-cell model performance (e.g., if trained on NASA PCoE 18650 cells) from EV-pack claims; gate out-of-distribution inputs and unsupported chemistries.
5. **Minimum history gating:** Flag batteries with too few observed cycles as `insufficient_history` instead of extrapolating guesses. Choose exact minimums empirically in Phase 2.
6. **Honest baseline-first evaluation:** Benchmark simple baselines (persistence / linear fade extrapolation) before more complex models. Record real held-out MAE, RMSE, bias, and interval coverage in `model_registry.eval_metrics` — leave `NULL` until actually trained and verified.
7. **Reproducibility:** Record dataset hash/version, conversion script (if any), feature schema version, random seed, and Python dependency versions for every training run.
