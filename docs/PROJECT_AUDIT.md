# Jaundice AI — Phase 0 Complete Project Audit Report

> **Audit Scope & Integrity Policy:** Executed strictly read-only across `D:\Jaundice-AI`, `https://github.com/vignesh-developer6766/Jaundice-AI.git` (`origin/main`), local WSL2 Linux (`Python 3.12.16`), and Windows Node.js (`v24.16.0`). Existing working files, notebooks, datasets, and `models/liver_disease_pipeline.pkl` were preserved untouched. Every finding below was directly observed from files or live tool execution during Phase 0.

---

## 1. Existing Architecture

The repository currently implements a **three-module experimental research platform** (`Modules A, B, and C`), without a relational database, user authentication, computer-vision sclera pipeline, PDF generator, or LLM assistant yet:

```text
React 19 + TypeScript + Vite (frontend/, 11 routes, in-memory state only)
         │  HTTPS JSON (VITE_API_BASE_URL, origin-restricted CORS)
         ▼
FastAPI Backend (app/main.py + backend/app/)
  ├── Legacy Routes: GET /, GET /health, POST /predict (models/liver_disease_pipeline.pkl)
  ├── Unified v1 ML: GET /api/v1/health, POST /api/v1/predict, GET /api/v1/models/metrics
  ├── Explainable AI: POST /api/v1/explain, GET /api/v1/explain/global (shap.ExactExplainer)
  └── WHO Analytics: GET /api/v1/analytics/{overview,countries,mortality-trends,age-groups,gender,country-comparison}
         │
         ├── ml/artifacts/models/ (LR, RF, XGBoost, Hybrid Soft-Voting Ensemble)
         ├── data/raw/ilpd.csv & data/public_health/processed/*.csv (WHO GHO)
         └── [MISSING] PostgreSQL / SQLAlchemy / Alembic, CV Sclera service, PDF service, LLM service
```

---

## 2. Existing Working Features (Verified Running in Phase 0)

| Component | Verified Status | Evidence |
| :--- | :--- | :--- |
| **Core ML Preprocessing (`ml/src/preprocessing.py`)** | **Working** | `583 × 11` raw ILPD → `13` exact duplicates removed → `570 × 11`, stratified `80/20` (`456 / 114`), `ColumnTransformer` + fold-wise `SMOTE`. |
| **Individual + Hybrid Ensemble (`ml/src/train_models.py`, `ensemble.py`, `evaluate.py`)** | **Working** | `LR` (`0.3360`), `RF` (`0.3325`), `XGBoost` (`0.3315`) & `Hybrid` ensemble saved and evaluated on untouched `n = 114` test set; paper confusion-matrix discrepancy (`75.44%` vs `92.00%`) audited honestly. |
| **SHAP Explainability (`ml/src/explain.py`, `shap_service.py`)** | **Working** | `ExactExplainer` on class-1 probability (`base_value = 0.624187`, `max_additivity_error = 3.66e-15`), aggregates `Gender_Female + Gender_Male → Gender`. |
| **WHO GHO Public-Health ETL & API (`public_health_etl.py`, `analytics.py`)** | **Working** | `4` clean WHO GHO tables (`1,080`, `1,071`, `252`, `159` rows) served across all `6` `/api/v1/analytics/*` routes without unit mixing. |
| **Unified & Legacy FastAPI Routes (`app/main.py`, `backend/app/`)** | **Working** | Legacy `/`, `/health`, `/predict` plus `/api/v1/health`, `/api/v1/predict`, `/api/v1/models/metrics`, `/api/v1/explain`, `/api/v1/explain/global`, `/api/v1/analytics/*`. |
| **Automated Test Suites** | **Working** | `72 passed` in WSL2 Linux `pytest` (`tests/` + `backend/tests/`); `19 passed` in `frontend` `node --test`; `oxlint` (`0 warnings, 0 errors`); `vite build` (`2,280` modules) passed. |

---

## 3. Incomplete / Missing Features (Required by New Target Architecture)

1. **PostgreSQL + SQLAlchemy + Alembic (`PHASE 15`):**
   - `sqlalchemy`, `alembic`, `psycopg2`/`psycopg`, and `psql` are **not installed**.
   - Missing `backend/app/database/`, `backend/app/models/` (`Users`, `Patients`, `Assessments`, `Predictions`, `ModelVersions`, `GeneratedReports`, `AuditLogs`), and migration config.
2. **Authentication, RBAC & Security (`PHASE 13 D`, `PHASE 10`):**
   - Missing `passlib`, JWT (`PyJWT` / `python-jose`), `slowapi` rate limiting, password hashing, `/api/v1/auth/*` endpoints, and access-control guards.
3. **Patient History & Tracking (`PHASE 10`):**
   - Assessments currently live in ephemeral React state only; missing `POST /api/v1/patients`, `GET /api/v1/patients`, `GET /api/v1/patients/{patient_id}/history`, historical LFT trend charts, and history export.
4. **Eye Image / Sclera Analysis (`PHASE 9`):**
   - Missing `computer_vision/` directory, `torch`, `cv2`, `transformers`, sclera segmentation/quality checks, `/api/v1/eye-analysis` route, and audited sclera dataset acquisition plan.
5. **PDF Report Generation (`PHASE 11`):**
   - Missing `reportlab`/`weasyprint`/`fpdf`, `/api/v1/reports/generate` endpoint, and frontend Medical Reports page.
6. **AI Health Information Assistant (`PHASE 12`):**
   - Missing backend LLM service, `POST /api/v1/assistant/chat`, safety/prompt-guardrails, and frontend AI Health Assistant UI.
7. **Model Monitoring, Registry & Admin Dashboard (`PHASE 13 A/B/C`, `PHASE 14`):**
   - Missing `GET /api/v1/models/status` tracking endpoint (only `GET /api/v1/models/metrics` exists), DB-backed Model Registry, Admin/Settings UI, and Top Bar navigation (`Logo`, `Search`, `Notifications`, `User Profile`, `Settings`).
8. **Experimental Risk Presentation (`PHASE 6`):**
   - `/api/v1/predict` returns binary class + `class_1_probability` without explicitly documented Low/Moderate/High experimental probability band methodology (and boundaries distinguishing them from medical severity/mortality).
9. **Frontend Test Tooling & Documentation (`PHASE 3, 16, 17`):**
   - Missing `docs/UI_DESIGN.md` and `docs/WINDOWS_ENVIRONMENT_ISSUES.md`; frontend currently uses `node --test` instead of Vitest + React Testing Library + Playwright; `.gitkeep` placeholder files still sit in `frontend/src/components/{analytics,dashboard,patient,prediction}` and `hooks/`.

---

## 4. Broken Components & UI Defects Identified

Automated CSS module auditing (`audit_css_modules.py`) and code inspection detected these exact defects in the current repository:

1. **Missing CSS Module Classes on Results Empty State ([ResultsPage.tsx](file:///d:/Jaundice-AI/frontend/src/pages/ResultsPage.tsx) vs [ResultsPage.module.css](file:///d:/Jaundice-AI/frontend/src/pages/ResultsPage.module.css)):**
   - `ResultsPage.tsx` references `styles.emptyCard`, `styles.emptyCopy`, and `styles.emptyIcon`, which do not exist in `ResultsPage.module.css` (which defines `.emptySection`, `.guideCard`, `.guideIcon`), causing empty-state card styling to fail silently (`class="undefined"`).
2. **Missing CSS Class on Dashboard Empty State ([DashboardPage.tsx](file:///d:/Jaundice-AI/frontend/src/pages/DashboardPage.tsx) vs [DashboardPage.module.css](file:///d:/Jaundice-AI/frontend/src/pages/DashboardPage.module.css)):**
   - `DashboardPage.tsx` uses `styles.emptyValue`, whereas `DashboardPage.module.css` defines `.statusEmpty`.
3. **Undefined Sidebar Label Class & Clipped Desktop Sidebar Height ([AppShell.tsx](file:///d:/Jaundice-AI/frontend/src/components/layout/AppShell.tsx), [AppShell.module.css](file:///d:/Jaundice-AI/frontend/src/components/layout/AppShell.module.css)):**
   - `AppShell.tsx` references `styles.navLabel` (undefined in `AppShell.module.css`).
   - `.sidebar` uses `height: 100dvh` without `overflow-y: auto`, pushing the sidebar health footer below the bottom viewport edge on `800px` laptops when all 11 navigation links are rendered.
4. **Bare Global Section Class Names ([AnalyticsPage.tsx](file:///d:/Jaundice-AI/frontend/src/pages/AnalyticsPage.tsx), [CountryComparisonPage.tsx](file:///d:/Jaundice-AI/frontend/src/pages/CountryComparisonPage.tsx)):**
   - Both pages apply `className="section"` (undefined global class) instead of `className={styles.section}`.
5. **Unusable Local Windows `venv/`:**
   - `D:\Jaundice-AI\venv\` exists, but Windows Application Control blocks local `venv` Python/pip and compiled `.pyd` extensions locally.

---

## 5. Dataset Status

- **ILPD Raw ([data/raw/ilpd.csv](file:///d:/Jaundice-AI/data/raw/ilpd.csv)):** Verified `583 × 11` with exact expected columns: `Age` (`int64`), `Gender` (`object`), `TB` (`float64`), `DB` (`float64`), `Alkphos` (`int64`), `Sgpt` (`int64`), `Sgot` (`int64`), `TP` (`float64`), `ALB` (`float64`), `A/G Ratio` (`float64`), `Selector` (`int64`).
- **Missing Values & Duplicates:** `4` missing entries in `A/G Ratio` only; `13` exact duplicate rows (`570 × 11` after deduplication).
- **Class Distribution:** Raw `Selector` `{1: 416, 2: 167}`; Deduplicated `{1: 406, 2: 164}`.
- **Train/Test Separation:** Stratified `80/20` (`456 / 114`) with zero index overlap and training-fold-only `SMOTE`.
- **Public Health Data (`data/public_health/`):** Real WHO GHO JSON + cleaned CSVs present and passing ETL checks.

---

## 6. Model Status

- **Legacy Baseline ([models/liver_disease_pipeline.pkl](file:///d:/Jaundice-AI/models/liver_disease_pipeline.pkl)):**
  - Present (`2,956,027` bytes), loads cleanly under Linux `scikit-learn==1.6.1`, steps `['preprocessor', 'classifier']`, expects exact `['Age', 'Gender', 'TB', 'DB', 'Alkphos', 'Sgpt', 'Sgot', 'TP', 'ALB', 'A/G Ratio']`, classes `[1, 2]`. Preserved untouched.
- **Research Pipelines (`ml/artifacts/models/*.pkl`):**
  - `logistic_regression_pipeline.pkl` (`31,366` bytes), `random_forest_pipeline.pkl` (`799,863` bytes), `xgboost_pipeline.pkl` (`263,407` bytes), `hybrid_ensemble_pipeline.pkl` (`1,034,481` bytes) — all load and predict cleanly with binary classes `[0, 1]` mapped back to Selector `2` / `1` cleanly in `PredictionService`.
- **Eye Image / Sclera CV Model:** Not present yet (no dataset/weights).

---

## 7. Frontend Status

- React 19 + TypeScript + Vite 8 application builds (`tsc -b && vite build`, `2.06s`), passes `oxlint` (`0` warnings/errors), and passes `19/19` Node unit/API client tests.
- Uses CSS Modules rather than Tailwind or Recharts/Plotly (custom accessible SVG charts currently implemented).
- Top navigation bar (`Search`, `Notifications`, `User Profile`, `Settings`), Patient History UI, Eye Image Analysis UI, Medical Reports UI, AI Health Assistant UI, and Admin/Settings pages do not exist yet, and the 4 CSS bugs listed in Section 4 need fixing.

---

## 8. Backend Status

- `app/main.py` and `backend/app/main.py` run cleanly in Linux (`uvicorn app.main:app`), passing `72/72` pytest tests.
- Currently stateless (no database layer, no Alembic migrations, no auth/JWT, no `/api/v1/models/status`, `/api/v1/eye-analysis`, `/api/v1/patients*`, `/api/v1/reports/generate`, or `/api/v1/assistant/chat`).

---

## 9. Deployment & GitHub Status

- **Git Synchronization:** `origin/main` is at `b85ec3e`; local `HEAD` is ahead at `d1c1d6f` with additional local changes across Phases 9–15 uncommitted in working tree.
- **Render Blueprint ([render.yaml](file:///d:/Jaundice-AI/render.yaml)):** Configured for Python `3.12.10` (`uvicorn app.main:app`) + Static Site (`frontend/dist`) — **no PostgreSQL service block yet** and **not yet deployed/verified on live Render**.
- **CI ([ci.yml](file:///d:/Jaundice-AI/.github/workflows/ci.yml)):** Configured for `ubuntu-latest` Python `3.12` + Node `24`.

---

## 10. Windows-Related Issues

- **Application Control Policy:** Blocks native Windows Python `venv` binaries and compiled `.pyd` extensions (`murmurhash`, earlier `oxlint.win32-x64-msvc.node` transient block). Local ML/backend execution is cleanly offloaded to **WSL2 Ubuntu Linux** (`~/.venvs/jaundice-ai`), **Google Colab**, and **Render Linux** without disabling Windows security.
- **Git TLS Error (`schannel: SEC_E_UNTRUSTED_ROOT`):** Bypassed safely via `git -c http.sslBackend=openssl ...` (never `http.sslVerify=false`).
- Formal `docs/WINDOWS_ENVIRONMENT_ISSUES.md` has not been created yet.

---

## 11. Recommended Improvements

1. **Fix Immediate CSS & Sidebar Defects:** Repair missing CSS classes (`ResultsPage`, `DashboardPage`, `AnalyticsPage`, `CountryComparisonPage`, `AppShell`) and add `.sidebar { overflow-y: auto; }` alongside a true Medical SaaS layout (`Top Navigation` + refined palette/spacing documented in `docs/UI_DESIGN.md`).
2. **Add Persistence, Auth & Auditability Incrementally:** Introduce SQLAlchemy + Alembic with PostgreSQL target (SQLite local dev fallback in WSL2) for `Users`, `Patients`, `Assessments`, `Predictions`, `ModelVersions`, `GeneratedReports`, and `AuditLogs` with JWT + PBKDF2/bcrypt auth and rate limiting.
3. **Research-Honest Additions:** Keep **Eye Image Analysis** strictly gated/verified against authentic public sclera datasets (or explicitly mark dataset acquisition & experimental status without synthetic image fabrication), keep **AI Assistant** strictly key-protected on the backend with hard non-diagnostic guardrails, and document exact experimental probability bands if displayed.
4. **Upgrade Frontend Testing:** Add Vitest + React Testing Library (+ Playwright integration coverage where supported) alongside existing Node tests and `pytest`.

---

## 12. Implementation Priorities (Phase Roadmap)

1. **Phase 1 — Architecture & Technical Design:** Finalize full modular directory specs (`backend/app/database`, `backend/app/models`, `computer_vision/`, `docs/ARCHITECTURE.md`) preserving all working code.
2. **Phase 2 — UI/UX Design System & CSS Fixes (`docs/UI_DESIGN.md`):** Research clinical SaaS patterns, fix all 4 existing CSS bugs, add top header (`Search`, `Notifications`, `Profile`, `Settings`) + scrollable sleek medical sidebar and cohesive design tokens.
3. **Phase 3 — Backend Foundation, Database & Security (SQLAlchemy, Alembic, JWT/RBAC, Monitoring):** Establish DB schema, migrations, auth, `/api/v1/models/status`, rate limiting, and DB/auth pytest tests.
4. **Phases 4–7 — Verify Core LFT / Ensemble / Risk Categories / SHAP / Mortality Modules:** Align `/api/v1/predict` risk-category presentation (`PHASE 6` boundaries) and ensure complete DB auditability & error-free UI integration.
5. **Phase 8 — Patient History & Tracking:** `POST/GET /api/v1/patients*`, LFT history comparison charts, CSV/JSON export, and RBAC tests.
6. **Phase 9 — PDF Report Generation:** Server-side PDF synthesis (`POST /api/v1/reports/generate`) + Medical Reports page + missing/long-text layout tests.
7. **Phase 10 — Eye Image (Sclera) Research Module:** Legitimate dataset audit/acquisition plan + OpenCV sclera quality/cropping pipeline + `POST /api/v1/eye-analysis` (clearly marked experimental/incomplete if labelled clinical images require external access).
8. **Phase 11 — AI Health Information Assistant:** Backend-only configurable LLM service (`POST /api/v1/assistant/chat`) with medical disclaimers, validation, rate limits, and graceful unconfigured fallback.
9. **Phase 12 — Admin Dashboard, Model Registry & Windows Docs:** Admin UI, system logs/metrics, `docs/WINDOWS_ENVIRONMENT_ISSUES.md`.
10. **Phases 13–15 — Complete QA (`Vitest` + `RTL` + `Playwright` + `Pytest`), Render PostgreSQL + Web + Static Deployment & Final Verification.**

---

**Phase 0 Complete — Awaiting Your Approval** before modifying any existing files or starting **Phase 1 — Architecture & Technical Design**.
