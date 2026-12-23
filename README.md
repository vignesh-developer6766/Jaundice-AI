# Jaundice AI — Clinical Intelligence & Research Platform

> **Scientific Disclaimer:** For educational and research purposes only. This experimental ILPD prediction is not a medical diagnosis, does not grade clinical jaundice severity, and must not replace a qualified healthcare professional.

Jaundice AI is an end-to-end full-stack Machine Learning, Explainable AI (SHAP), Public-Health Mortality Analytics, Authenticated Longitudinal History, PDF Reporting, and Guarded Educational Health Information platform inspired by the research paper *"An AI-Driven Framework for Jaundice Severity and Patient Mortality Risk Estimation"*.

---

## 1. Research Problem & Scope Honesty

Clinical liver function tests (`TB`, `DB`, `Alkphos`, `Sgpt`, `Sgot`, `TP`, `ALB`, `A/G Ratio`) alongside `Age` and `Gender` support evaluation of suspected hepatobiliary dysfunction. However, the public **Indian Liver Patient Dataset (ILPD)** provides binary group labels (`Selector 1` vs `Selector 2`) without jaundice severity grades or individual mortality outcomes.

This application enforces strict scientific transparency across all implemented modules:
1. **Patient LFT Risk Assessment (`Modules 1–3`):** Leakage-free preprocessing + fold-wise SMOTE across **Logistic Regression**, **Random Forest**, **XGBoost**, weighted soft voting, and a stacking comparison. The serving candidate is selected by repeated-CV ROC-AUC, with a constant-positive dummy baseline and out-of-fold-derived experimental probability bands.
2. **Explainable AI (`Module 4`):** Model-agnostic exact Shapley attributions (`shap.ExactExplainer`) for the selected pipeline in Selector-1 probability space, showing how the 10 raw markers contribute relative to the training baseline.
3. **Global Public-Health Mortality Analytics (`Module 5`):** Population-level cirrhosis and chronic viral hepatitis analytics sourced from official **World Health Organization Global Health Observatory (WHO GHO)** datasets—completely separate from individual patient predictions.
4. **Experimental Eye Image (Sclera) Analysis (`Module 6`):** Validates uploaded eye image format, resolution, brightness, sharpness, and bright sclera ROI exclusion of the dark iris—explicitly reporting `trained_model_available: false` with zero fabricated CV diagnoses until a licensed clinical sclera dataset is curated ([ACQUISITION_AND_ANNOTATION_PLAN.md](file:///d:/Jaundice-AI/computer_vision/datasets/ACQUISITION_AND_ANNOTATION_PLAN.md)).
5. **Authenticated Longitudinal Patient History (`Module 7`):** Optional researcher/clinician registration & JWT-protected RBAC coded-subject persistence (`SQLAlchemy` + `Alembic` over PostgreSQL/SQLite) with longitudinal trend charts and formula-injection-safe CSV export. Anonymous memory-only assessment remains supported without sign-in.
6. **PDF Assessment Reports (`Module 8`):** Downloadable ReportLab clinical-research PDF embedding the 10 LFT inputs, Selector classification, SHAP Matplotlib bar visualization, and mandatory non-diagnostic disclaimers.
7. **AI Health Information Assistant & Admin RBAC Telemetry (`Module 9`):** Educational liver-biomarker/ML explainer with deterministic safety guardrails refusing diagnosis/prescriptions, rate limiting (`20 req/60s`), optional server-side LLM integration (`OpenAI`/`Gemini` or verified glossary fallback), live `/api/v1/models/status` monitoring, and `admin`-only `/api/v1/admin/overview` audit counts.

---

## 2. System Architecture

```text
                       JAUNDICE AI PLATFORM
                                |
           React 19 + TypeScript 7 + Vite 8 Clinical SaaS UI
        (11-Item Sidebar + Top Search/Profile + Memory-Safe JWT)
                                |
                         HTTPS JSON / CORS
                                |
             Unified FastAPI Backend (app/main.py & backend/app/)
          +---------------------+---------------------+
          |                     |                     |
    ML & XAI CORE        AUTH, HISTORY & CV      PUBLIC HEALTH & GENAI
  Logistic Regression   JWT PBKDF2 + RBAC Admin  WHO GHO Processed CSVs
  Random Forest         SQLAlchemy + Alembic DB  Cirrhosis / HBV / Trends
  XGBoost + Ensemble    ReportLab PDF + Charts   Guarded Educational QA
  ExactExplainer SHAP   Sclera ROI Quality Gate  (Zero PII in Logs/LLM)
```

---

## 3. Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React `19.3`, TypeScript `~7.0`, Vite `8.4`, React Router `7`, CSS Modules, Lucide Icons, custom accessible SVG visualizations |
| **Backend API** | FastAPI, Pydantic v2, Uvicorn, SQLAlchemy `>= 2.0`, Alembic, PyJWT (`HS256` + PBKDF2-SHA256), ReportLab, Pillow, Python `3.12` |
| **Machine Learning** | Scikit-learn (`1.6.1`), imbalanced-learn (`0.14.2`, fold-wise SMOTE), XGBoost (`3.4.1`, `xgboost-cpu`), NumPy (`2.4.6`), Pandas (`2.2.3`), Joblib (`1.6.0`) |
| **Explainable AI** | SHAP (`0.54.1`, `ExactExplainer`), Matplotlib (`3.11.2`) |
| **Public Health Data** | WHO Global Health Observatory (GHO) OData API (`WHO Open Data / CC BY 4.0 IGO`) |
| **Testing & CI** | Pytest (`90` backend/ML/SHAP/DB/Auth/PDF/CV/E2E tests), Vitest + React Testing Library (`6` component tests), Node test runner (`23` API/validation tests), `oxlint`, GitHub Actions (`ubuntu-latest`) |
| **Deployment Target** | Render PostgreSQL + Render Linux Web Service + Render Static Site via [render.yaml](file:///d:/Jaundice-AI/render.yaml) |

---

## 4. Repository Structure

```text
Jaundice-AI/
├── app/
│   └── main.py                         # Primary FastAPI entrypoint (mounts unversioned and /api/v1 routers)
├── backend/
│   ├── alembic.ini                     # Alembic configuration & migration scripts (alembic/versions/)
│   ├── app/
│   │   ├── main.py                     # Modular FastAPI factory (create_app) with DB lifespan seeding
│   │   ├── api/                        # health, auth, patients, prediction, explainability, analytics, reports, eye_analysis, assistant, admin
│   │   ├── core/                       # config.py & security.py (PBKDF2, JWT, RBAC, sliding-window rate limiter)
│   │   ├── database/                   # session.py & 7-table ORM wiring
│   │   ├── models/                     # entities.py (User, Patient, Assessment, Prediction, ModelVersion, GeneratedReport, AuditLog)
│   │   ├── schemas/                    # Strict Pydantic v2 request/response contracts
│   │   └── services/                   # model_loader, prediction, shap, analytics, monitoring, patient_history, report, assistant
│   ├── tests/                          # Cross-module Pytest unit & E2E integration suites
│   └── requirements.txt
├── computer_vision/
│   ├── datasets/                       # ACQUISITION_AND_ANNOTATION_PLAN.md
│   └── src/sclera_pipeline.py          # Honest sclera ROI & image quality gate (untrained classifier)
├── ml/
│   ├── notebooks/                      # 01_data_exploration..06_shap_explainability Colab-ready notebooks
│   ├── src/                            # preprocessing.py, train_models.py, ensemble.py, evaluate.py, explain.py, public_health_etl.py
│   └── artifacts/                      # models/*.pkl, metrics/*.json|csv, metadata/*.json|npy, plots/*.png
├── data/
│   ├── raw/ilpd.csv                    # Raw UCI ILPD (583 x 11)
│   └── public_health/                  # Raw WHO GHO JSONs & cleaned CSVs + metadata
├── models/
│   └── liver_disease_pipeline.pkl      # Original baseline pipeline preserved untouched
├── frontend/
│   ├── src/                            # components/, constants/, context/, layouts/, pages/, services/, styles/, types/, utils/
│   ├── tests/                          # AppUi.test.tsx (Vitest/RTL), validation.test.ts, predictionApi.test.ts, researchApi.test.ts
│   ├── vitest.config.ts
│   └── .env.example
├── docs/                               # architecture.md, UI_DESIGN.md, api_documentation.md, testing_report.md, deployment_guide.md, etc.
├── tests/                              # Legacy API, contract static, ML & ETL pytest suites
├── .env.example
├── render.yaml
└── requirements.txt
```

---

## 5. Datasets, ML Pipeline & Paper Audit

- **UCI ILPD (`583 × 11`):** Dropped `13` exact duplicates → `570 × 11` (`406` Selector 1 / `164` Selector 2); `4` missing values in `A/G Ratio`. Stratified `80/20` split (`456` train / `114` untouched test, `random_state=42`) with leak-free `ColumnTransformer` + fold-wise `SMOTE`. See [`docs/dataset_documentation.md`](file:///d:/Jaundice-AI/docs/dataset_documentation.md).
- **Legacy pre-Phase-2 model results:** The following table describes checked-in artifacts produced by the previous 5-fold workflow. They are not results from the current repeated-CV pipeline; retrain and regenerate artifacts before using or publishing model metrics.

| Model | CV ROC-AUC | Test Accuracy | Precision | Recall | F1 Score | Test ROC-AUC | Test PR-AUC | TP / TN / FP / FN |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Logistic Regression** | `0.7460` | `0.6491` | `0.9184` | `0.5556` | `0.6923` | `0.7871` | `0.9143` | `45 / 29 / 4 / 36` |
| **Random Forest** | `0.7384` | `0.6754` | `0.8548` | `0.6543` | `0.7413` | `0.7310` | `0.8947` | `53 / 24 / 9 / 28` |
| **XGBoost** | `0.7361` | `0.5877` | `0.7429` | `0.6420` | `0.6887` | `0.7048` | `0.8825` | `52 / 15 / 18 / 29` |
| **Hybrid Ensemble** | `0.7449` | `0.6491` | `0.8596` | `0.6049` | `0.7101` | `0.7228` | `0.8920` | `49 / 25 / 8 / 32` |

> **Research Paper Confusion-Matrix Audit:** The reference study reported `92.00%` accuracy alongside counts `TP=64, TN=22, FP=11, FN=17` (`n=114`), whereas direct calculation from those counts yields `75.44%` accuracy (`85.33%` precision, `79.01%` recall, `82.05%` F1). Only reproducible project metrics appear in the live UI. See [`docs/model_documentation.md`](file:///d:/Jaundice-AI/docs/model_documentation.md).

- **WHO GHO Mortality Data (`Module 5`):** `SA_0000001457` (`180` countries, 2019), `SA_0000001457_ARCHIVED` (`107` countries, `2000–2005, 2012`), `HEPATITIS_DEATHS_RATE` (`2015–2024`), and `HEPATITIS_HBV_DEATHS_NUM` (`159` countries, `2022`). See [`docs/public_health_dataset_documentation.md`](file:///d:/Jaundice-AI/docs/public_health_dataset_documentation.md).

---

## 6. Development Environment

Use **GitHub Codespaces** for Linux-based development and **Google Colab** for model training. The repository includes a Codespaces dev container with Python 3.12, Node.js 24, and forwarded frontend/API ports. Its first setup installs the existing Python development requirements and runs `npm ci` from `frontend/`.

1. Open the repository in a Codespace and wait for container setup to finish.
2. Use `.env.example` and `frontend/.env.example` as references for required settings. Never commit `.env` files or real credentials.
3. In the Codespace terminal, start the API with `ALLOWED_ORIGINS="https://${CODESPACE_NAME}-5173.app.github.dev" uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`.
4. In a second terminal, start the frontend with `VITE_API_BASE_URL="https://${CODESPACE_NAME}-8000.app.github.dev" npm --prefix frontend run dev -- --host 0.0.0.0`.
5. Open the forwarded frontend port (5173); the API is available on the forwarded port 8000.

Train models in Google Colab using the notebooks in `ml/notebooks/`, then transfer reviewed artifacts through the repository workflow. Do not run training or backend Python locally on a managed Windows machine if its application-control policy blocks Python binaries or native extensions. Do not disable Defender, Application Control, or Git SSL verification. For Windows Git certificate errors, use Codespaces or ask the network administrator to resolve the certificate chain.

The existing [Render blueprint](render.yaml) defines the deployment services. Keep deployment secrets in Render's environment settings, not in the repository.

---

## 7. Verification, API Reference & Deployment

- **API Documentation:** [`docs/api_documentation.md`](file:///d:/Jaundice-AI/docs/api_documentation.md)
- **QA & Automated Test Results:** [`docs/testing_report.md`](file:///d:/Jaundice-AI/docs/testing_report.md) (`90` backend/ML/E2E pytest tests, `6` Vitest + React Testing Library tests, `23` Node API/validation tests, `0` `oxlint` warnings/errors, clean `vite build`, and live browser E2E checks across desktop & `390×844` mobile)
- **Deployment Guide & Render Blueprint:** [`docs/deployment_guide.md`](file:///d:/Jaundice-AI/docs/deployment_guide.md) and [`render.yaml`](file:///d:/Jaundice-AI/render.yaml)
