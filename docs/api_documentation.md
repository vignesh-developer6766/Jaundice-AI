# Jaundice AI — Backend API Documentation

> **Unified Service Entrypoints:** Both `uvicorn app.main:app` (used by Render deployment) and `uvicorn backend.app.main:app` mount the same FastAPI routers. The unversioned `/health`, `/model-info`, `/predict`, `/countries`, and `/mortality` routes provide the compact blueprint API; `/api/v1/*` remains available for the full application.

---

## 1. Unversioned Blueprint Routes

| Method | Path | Purpose | Notes |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Welcome & version banner | Returns service metadata (`Jaundice AI`) |
| `GET` | `/health` | Deployment readiness check | Reports selected model and WHO analytics availability |
| `GET` | `/model-info` | Selected model provenance | Returns the CV-selected key, thresholds, available CV/test metrics, and limitations |
| `POST` | `/predict` | Individual screening estimate | Validates 10 ILPD features, uses the selected model and decision threshold, and returns a disclaimer |
| `GET` | `/countries` | 2019 cirrhosis country ranking | Supports country, year, age-group, and sex filters; other ranking years return `422` |
| `GET` | `/mortality` | Source-separated mortality observations | Supports year, ISO-3 country, age-group, and sex filters; does not combine incompatible indicators |

---

## 2. Core ML, Health & Explainability (`v1`)

| Method | Path | Purpose | Key Behavior |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/health` | Unified readiness check | Reports `Healthy`/`Degraded`, baseline and research model statuses, selected model key, SHAP & WHO GHO data status |
| `POST` | `/api/v1/predict` | Experimental ILPD classification | Accepts 10 ILPD features (`PatientInput`); `model_key` is an optional override, otherwise the CV-selected model is used |
| `GET` | `/api/v1/models/metrics` | Verified CV & test metrics + paper audit | Serves verified `model_metadata.json` metrics, ensemble weights, and confusion-matrix audit |
| `GET` | `/api/v1/models/status` | Live monitoring telemetry | Reports loaded pipelines, active model version, prediction count, error count, avg latency, DB connection status, and honest drift status |
| `POST` | `/api/v1/explain` | Individual patient SHAP waterfall | Computes `ExactExplainer` values in Selector-1 probability space summed to the 10 raw ILPD features |
| `GET` | `/api/v1/explain/global` | Global SHAP summary | Returns held-out test (`n=114`) mean `|SHAP|` rankings (`shap_global_summary.json`) |

---

## 3. Authentication, Patient History & Admin RBAC

| Method | Path | Auth / RBAC | Purpose |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register` | Public (rate-limited `25/60s`) | Registers `researcher` or `clinician` account (self-assigned `admin` disallowed) with PBKDF2-SHA256 hashing & JWT issuance |
| `POST` | `/api/v1/auth/login` | Public (rate-limited `25/60s`) | Verifies credentials cleanly with audit log & returns signed HS256 JWT |
| `GET` | `/api/v1/auth/me` | Bearer JWT | Returns current authenticated user profile (`UserSummary`) |
| `POST` | `/api/v1/patients` | Bearer JWT | Creates a coded patient profile (`patient_code`, `display_label`, optional `notes`) owned by the user |
| `GET` | `/api/v1/patients` | Bearer JWT | Lists coded patient profiles visible to the signed-in user (`search` filter supported) |
| `POST` | `/api/v1/patients/{patient_id}/assessments` | Owner or `admin` | Runs ML + SHAP evaluation and persists longitudinal assessment/prediction rows in SQLite/PostgreSQL |
| `GET` | `/api/v1/patients/{patient_id}/history` | Owner or `admin` | Retrieves chronological assessments and biomarker trend series (`403` for other users) |
| `GET` | `/api/v1/patients/{patient_id}/export.csv` | Owner or `admin` | Streams formula-injection-safe CSV download of assessment history |
| `GET` | `/api/v1/admin/overview` | `admin` role strictly (`403` otherwise) | Returns DB table counts across all 7 tables, monitoring telemetry, and last 15 non-PII `AuditLog` entries |

---

## 4. PDF Reports, Experimental Sclera CV & Educational Assistant

| Method | Path | Purpose | Notes |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/reports/generate` | Generates ReportLab PDF report (`application/pdf`) | Embeds submitted 10 LFT inputs, classification, experimental band, Matplotlib SHAP chart, optional eye summary, and disclaimer; links to `assessment_id` if owned & authenticated |
| `GET` | `/api/v1/eye-analysis/status` | Reports sclera CV module status | Explicitly reports `trained_model_available: false` until clinical dataset & fine-tuned weights exist |
| `POST` | `/api/v1/eye-analysis` | Multipart eye photo quality & sclera ROI check | Validates format (`JPEG`/`PNG`/`WEBP`, `<= 8 MB`), minimum resolution (`>= 128x128`), sharpness/brightness warnings, bright-sclera mask extraction; never outputs fake clinical diagnosis |
| `GET` | `/api/v1/assistant/status` | Reports educational assistant mode | Shows whether external OpenAI-compatible `LLM_API_KEY` is configured or verified local glossary mode is active |
| `POST` | `/api/v1/assistant/chat` | Educational biomarker & ML assistant (`20/60s` rate limit) | Answers biomarker/ILPD/SHAP terminology; refuses diagnosis confirmation or prescription/dosage queries (`safety_refusal: true`) |

---

## 5. Global Public-Health Analytics Endpoints ([analytics.py](file:///d:/Jaundice-AI/backend/app/api/analytics.py))

All analytics routes serve cleaned **WHO Global Health Observatory (GHO)** datasets from `data/public_health/processed/` and remain completely separate from individual patient ML inference.

| Method | Path | Purpose | Key Query Filters |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/analytics/overview` | Dataset inventory, attribution (`CC BY 4.0 IGO`), summary metrics & unavailable indicators | None |
| `GET` | `/api/v1/analytics/countries` | 2019 country cirrhosis rates + 2022 HBV deaths | `region`, `sex`, `age_group`, `search`, `sort_by`, `sort_order`, `limit` |
| `GET` | `/api/v1/analytics/mortality-trends` | Yearly trends for `hepatitis` (`2015–2024`) or `cirrhosis_archive` (`2000–2005, 2012`) | `indicator`, `spatial_type`, `spatial_code`, `region`, `sex`, `start_year`, `end_year` |
| `GET` | `/api/v1/analytics/age-groups` | 2019 cirrhosis rate summary across `15+ years` and `All ages` + unavailable note | `region`, `sex`, `by_region` |
| `GET` | `/api/v1/analytics/gender` | 2019 cirrhosis rate summary across `Both Sexes`, `Male`, `Female` | `region`, `age_group`, `by_region` |
| `GET` | `/api/v1/analytics/country-comparison` | Side-by-side comparison across non-mixed WHO indicators | `countries` (`IND,USA,CHN,BRA`), `age_group` |

---

## 6. Error Handling & Security Guarantees
- `401` / `403`: Missing/invalid Bearer JWT, inactive account, ownership violation, or non-admin accessing `/api/v1/admin/overview`.
- `404`: Requested country, spatial code, patient profile, or linked assessment not found.
- `409`: Duplicate registration email or duplicate `patient_code`.
- `422`: Validation failure (missing/negative lab inputs, invalid gender, corrupted/unsupported eye photo, weak password, invalid analytics filters).
- `429`: Sliding-window rate limit exceeded on `/api/v1/auth/*` or `/api/v1/assistant/chat`.
- `503` / `500`: Safe fallback error responses without exposing stack traces, server paths, or patient inputs in logs.
