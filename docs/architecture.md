# Jaundice AI — Full System Architecture & Technical Design

> **Scientific Boundary:** All ML, SHAP, and experimental Sclera Computer Vision outputs are educational research indicators only—not validated medical diagnoses, clinical jaundice severity grades, or individual mortality predictions. Population mortality statistics (`WHO GHO`) remain strictly separated from individual patient records.

---

## 1. End-to-End Platform Architecture

```text
USER / CLINICIAN / RESEARCHER
        │
        ▼
REACT 19 + TYPESCRIPT + VITE FRONTEND (frontend/src/)
  ├── Layouts: Clinical Top Header (Search, Notifications, Profile, Settings) + Scrollable Medical Sidebar
  ├── Core Modules (Implemented): Overview, Dashboard, Patient Assessment, Prediction Results, Explainable AI,
  │                               Global Analytics, Country Comparison, Model Performance, Dataset, About, Disclaimer
  └── Expanded Modules (Roadmap Phases 2-12): Eye Image Analysis, Patient History, Medical PDF Reports,
                                                AI Health Assistant, Admin & Settings
        │  REST JSON over HTTPS (CORS allowlist + JWT Bearer Auth)
        ▼
MODULAR FASTAPI BACKEND (app/main.py & backend/app/)
  ├── Core & Security (core/)        — AppSettings, CORS, JWT auth, RBAC, rate limits, safe error handling
  ├── ML & XAI Services (services/)  — ModelLoader, PredictionService, ShapExplainabilityService, ModelMonitoring
  ├── Analytics Service (services/)  — PublicHealthAnalyticsService (WHO GHO read-only CSVs)
  ├── Persistence Services           — AuthService, PatientHistoryService (SQLAlchemy ORM + Alembic -> PostgreSQL)
  ├── Report & Assistant Services    — PdfReportService, LlmAssistantService (server-side API key + clinical guardrails)
  └── CV Service                     — EyeScleraService (quality checks, sclera isolation, experimental CNN inference)
        │
        ├── PostgreSQL (or local WSL2 SQLite fallback): Users, Patients, Assessments, Predictions,
        │                                               ModelVersions, GeneratedReports, AuditLogs
        ├── ML Artifacts: models/liver_disease_pipeline.pkl + ml/artifacts/models/*.pkl + shap_background.npy
        ├── Public Health Data: data/public_health/processed/*.csv (WHO GHO CC BY 4.0 IGO)
        └── Computer Vision Workspace: computer_vision/ (datasets, models, src, evaluation)
```

---

## 2. Database & Domain Entities (Target Design — Implemented in Phase 3)

| Table | Purpose | Key Relationships |
| :--- | :--- | :--- |
| `users` | Authenticated researchers, clinicians, and admins | Has many `patients`, `assessments`, `audit_logs` |
| `patients` | Non-PII coded patient profiles (e.g. `patient_ref`, demographics) | Belongs to `users`; has many `assessments` & `generated_reports` |
| `assessments` | Timestamped 10-feature ILPD lab records (`Age`..`A/G Ratio`) | Belongs to `patients` & `users`; has many `predictions` |
| `predictions` | Model predictions, `class_1_probability`, `model_key`, risk band, SHAP JSON | Belongs to `assessments` & `model_versions` |
| `model_versions` | Tracked model metadata, CV/test metrics, artifact checksum/path | Referenced by `predictions` |
| `generated_reports` | PDF export audit metadata (`report_uuid`, path/hash, assessment reference) | Belongs to `assessments` & `users` |
| `audit_logs` | Security/event trail (auth events, report generation, errors; zero raw lab dumps) | Belongs to optional `users` |

---

## 3. Target Repository Layout (Preserving Working Components)

```text
Jaundice-AI/
├── app/main.py                    # Preserved Render & legacy FastAPI entrypoint (/, /health, /predict + /api/v1/*)
├── backend/
│   ├── app/
│   │   ├── api/                   # Modular FastAPI routers (health, prediction, explainability, analytics, auth, patients, reports, eye, assistant, admin)
│   │   ├── core/                  # Configuration, security, JWT, rate limiting
│   │   ├── database/              # SQLAlchemy engine, session, Base, Alembic migrations
│   │   ├── models/                # ORM models (User, Patient, Assessment, Prediction, ModelVersion, GeneratedReport, AuditLog)
│   │   ├── schemas/               # Pydantic request/response contracts
│   │   ├── services/              # Business logic & ML/SHAP/CV/PDF/LLM isolation
│   │   └── utils/                 # Shared sanitizers and formatters
│   └── tests/                     # Pytest integration & unit suites
├── ml/                            # Preprocessing, LR/RF/XGBoost/Hybrid ensemble, SHAP ExactExplainer, WHO ETL, notebooks
├── computer_vision/               # Research workspace for sclera-based experimental CV (datasets, notebooks, models, src, evaluation)
├── data/                          # Raw/processed ILPD + WHO GHO datasets
├── docs/                          # Project audit, architecture, UI design, API/dataset/model/testing/deployment/Windows docs
├── frontend/src/                  # layouts/, components/, pages/, services/, hooks/, types/, utils/, styles/
├── models/                        # Preserved legacy liver_disease_pipeline.pkl
├── .env.example                   # Sample environment variables (never commit .env)
└── render.yaml                    # Render Python Web Service + Static Site + Managed PostgreSQL blueprint
```

---

## 4. Environment Execution Strategy (Windows + WSL2 + Colab + Render)

- **Windows Host:** Code editing (VS Code), Git via `-c http.sslBackend=openssl`, Node `24` + Vite + TypeScript UI builds.
- **WSL2 Ubuntu Linux (`~/.venvs/jaundice-ai`):** Local FastAPI API execution, ML/SHAP verification, SQLAlchemy/Alembic tests, and full Pytest runs (respecting Windows Application Control policies without disabling Windows security).
- **Google Colab:** GPU/CPU notebook reproducibility for ML training (`ml/notebooks/`) and any future CV fine-tuning.
- **Render Linux:** Production backend hosting, managed PostgreSQL, and Vite static site hosting.
