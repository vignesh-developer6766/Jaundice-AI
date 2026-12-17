# Jaundice AI

> **Scientific Disclaimer:** For educational and research purposes only. This experimental ILPD prediction is not a medical diagnosis. Consult a qualified healthcare professional.

Jaundice AI is an experimental full-stack machine learning web application built around the **Indian Liver Patient Dataset (ILPD)** to classify 10 standard laboratory parameters into `Selector 1` (Liver Disease Class) or `Selector 2` (Non-Liver-Disease Class).

---

## 1. Project Overview & Problem Statement

Standard liver function panels produce multiple biochemical markers (`TB`, `DB`, `Alkphos`, `Sgpt`, `Sgot`, `TP`, `ALB`, `A/G Ratio`) alongside demographic attributes (`Age`, `Gender`). Jaundice AI demonstrates an end-to-end research pipeline—from dataset exploration and scikit-learn preprocessing to a prediction-only FastAPI backend and an accessible React + TypeScript healthcare interface.

**What this project is NOT:**
- Not a clinically validated jaundice diagnosis system.
- Does not estimate jaundice severity, generate treatment advice, or output medical risk scores / probability percentages.
- Does not store patient inputs in any database, browser storage, or analytics service.

---

## 2. System Architecture

```text
+-----------------------------------+       HTTPS (JSON / CORS)       +-----------------------------------+
|   React + Vite + TypeScript UI    | ------------------------------> |         FastAPI Backend           |
|   (frontend/ - Render Static)     | <------------------------------ |   (app/main.py - Render Linux)    |
|                                   |   GET /health, POST /predict    |                                   |
| - 7 accessible pages              |                                 | - Pydantic v2 input validation    |
| - Client-side ILPD validation     |                                 | - Origin-restricted CORS          |
| - In-memory state only (no DB)    |                                 | - scikit-learn Pipeline (.pkl)    |
+-----------------------------------+                                 +-----------------------------------+
```

---

## 3. Technology Stack

| Layer | Technology |
| :--- | :--- |
| **Frontend** | React 19, Vite 8, TypeScript, React Router, CSS Modules, Lucide Icons |
| **Backend** | FastAPI, Pydantic v2, Uvicorn, Pandas |
| **Machine Learning** | scikit-learn (`1.6.1`), joblib (`1.6.0`), NumPy (`2.4.6`) |
| **Exploration & Training** | Google Colab notebooks (`01_data_exploration.ipynb`, `02_model_training_evaluation.ipynb`), `ucimlrepo`, Matplotlib, Seaborn, SHAP |
| **Hosting Target** | Render Static Site (Frontend) + Render Linux Web Service (Backend) |

---

## 4. Dataset Description (ILPD)

Source: **UCI Machine Learning Repository — Indian Liver Patient Dataset (ID: 225)** (`fetch_ucirepo(id=225)`).

| Metric | Value |
| :--- | :--- |
| Raw dataset shape | `583` rows × `11` columns |
| Exact duplicate rows removed | `13` rows |
| Deduplicated dataset shape | `570` rows × `11` columns |
| Missing values | `4` missing values in `A/G Ratio` only (`566` non-null after dedup) |
| Target distribution (raw) | `Selector 1`: `416`, `Selector 2`: `167` |
| Target distribution (deduplicated) | `Selector 1`: `406` (~71.2%), `Selector 2`: `164` (~28.8%) |

### Required 10 Input Features

| Dataset Column | API Field (`PatientData`) | Type / Unit | Backend Constraint |
| :--- | :--- | :--- | :--- |
| `Age` | `age` | `int` (years) | `1 <= age <= 120` |
| `Gender` | `gender` | `str` | `"Male"` or `"Female"` (trimmed, title-cased) |
| `TB` | `total_bilirubin` | `float` (mg/dL) | `>= 0`, finite |
| `DB` | `direct_bilirubin` | `float` (mg/dL) | `>= 0`, finite |
| `Alkphos` | `alkaline_phosphotase` | `float` (IU/L) | `>= 0`, finite |
| `Sgpt` | `sgpt` (ALT) | `float` (IU/L) | `>= 0`, finite |
| `Sgot` | `sgot` (AST) | `float` (IU/L) | `>= 0`, finite |
| `TP` | `total_proteins` | `float` (g/dL) | `>= 0`, finite |
| `ALB` | `albumin` | `float` (g/dL) | `>= 0`, finite |
| `A/G Ratio` | `ag_ratio` | `float` (ratio) | `>= 0`, finite |

> Note: Clinical reference intervals are intentionally omitted so no unverified medical ranges are presented.

---

## 5. ML Workflow & Artifact Transparency

1. **Exploration Notebook (`01_data_exploration.ipynb`):**
   - Loads UCI ILPD (`583 × 11`), drops `13` exact duplicates (`570 × 11`), splits `80/20` stratified (`456` train / `114` test, `random_state=42`).
   - Imputes numeric columns with `SimpleImputer(strategy="median")` and `Gender` with `SimpleImputer(strategy="most_frequent")` + `OneHotEncoder(handle_unknown="ignore", sparse_output=False)`, then scales with `StandardScaler`.
   - Compares Logistic Regression, Decision Tree, and Random Forest on the 114-record test split:
     - **Logistic Regression:** Accuracy `0.7544`, Precision `0.7624`, Recall `0.9506`, F1 `0.8462`
     - **Decision Tree (`class_weight="balanced"`):** Accuracy `0.6491`, Precision `0.8060`, Recall `0.6667`, F1 `0.7297`
     - **Random Forest (`n_estimators=100`, `class_weight="balanced"`):** Accuracy `0.6754`, Precision `0.7340`, Recall `0.8519`, F1 `0.7886`
2. **Reproducible Training Notebook (`02_model_training_evaluation.ipynb`):**
   - Google Colab-compatible notebook reproducing the unified `Pipeline` (`ColumnTransformer` + `RandomForestClassifier(n_estimators=100, class_weight="balanced", random_state=42)`), stratified `80/20` split, 5-fold training CV, held-out Accuracy/Precision/Recall/F1/Confusion Matrix/ROC-AUC, feature importances, and `models/model_metadata.json` generation.
   - Saves to `models/liver_disease_pipeline_candidate.pkl` so the production `models/liver_disease_pipeline.pkl` is never overwritten until verified.
3. **Production Artifact (`models/liver_disease_pipeline.pkl`):**
   - Unified `sklearn.pipeline.Pipeline` (`ColumnTransformer` preprocessor + `RandomForestClassifier`) serialized with `scikit-learn==1.6.1`.

---

## 6. Backend API Documentation (`app/main.py`)

### `GET /`
Returns API metadata (`project`, `message`, `status`, `version`).

### `GET /health`
Returns server and model status:
```json
{
  "status": "Healthy",
  "application": "Jaundice AI",
  "model_loaded": true
}
```
When `model` fails to load, `status` reports `"Degraded"` and `model_loaded` is `false`.

### `POST /predict`
Prediction-only endpoint (no `predict_proba` or confidence percentages).

**Request Body (`application/json`):**
```json
{
  "age": 52,
  "gender": "Male",
  "total_bilirubin": 3.4,
  "direct_bilirubin": 1.6,
  "alkaline_phosphotase": 280,
  "sgpt": 78,
  "sgot": 92,
  "total_proteins": 6.2,
  "albumin": 2.9,
  "ag_ratio": 0.88
}
```

**Success Response (`200 OK`):**
```json
{
  "project": "Jaundice AI",
  "prediction": 1,
  "result": "Liver Disease Class (Selector 1)",
  "message": "Experimental ILPD liver-disease classification. This is not a medical diagnosis."
}
```
- `prediction: 1` → `"Liver Disease Class (Selector 1)"`
- `prediction: 2` → `"Non-Liver-Disease Class (Selector 2)"` *(never proof of good health)*

**Error Responses:**
- `400 Bad Request`: Gender is not `"Male"` or `"Female"`.
- `422 Unprocessable Entity`: Missing fields, non-numeric types, negative values, `NaN`/`Infinity`, or age outside `1..120`.
- `500 Internal Server Error`: Generic safe error message (internal tracebacks are logged server-side only).
- `503 Service Unavailable`: ML model is not loaded (`model is None`).

---

## 7. Frontend Structure (`frontend/`)

```text
frontend/
├── .env.example
├── index.html
├── package.json
├── vite.config.ts
└── src/
    ├── App.tsx                       # Route map & document title updates
    ├── main.tsx                      # Entry point (BrowserRouter + AssessmentProvider)
    ├── components/
    │   ├── common/                   # DisclaimerBanner, PageHeader, StatCard, StatusAlert
    │   └── layout/                   # AppShell (responsive sidebar + mobile drawer + footer)
    ├── constants/                    # Verified ILPD constants & navigation config
    ├── context/                      # Ephemeral React memory state (no browser storage)
    ├── pages/                        # Home, Dashboard, Assessment, Results, Model, Dataset, Disclaimer
    ├── services/                     # Typed fetch client (health + predict + timeouts + error mapping)
    ├── styles/                       # Design tokens, accessible globals, buttons
    ├── types/                        # Strict TypeScript interfaces for FastAPI contract
    └── utils/                        # Client-side ILPD validation
```

---

## 8. Installation & Local Run Commands

### Frontend (Windows / macOS / Linux)
Requires Node.js `>= 20` (verified on Node `24.16.0` / npm `11.13.0`):

```bash
cd frontend
npm install
cp .env.example .env
# Edit frontend/.env and set VITE_API_BASE_URL=http://127.0.0.1:8000
npm run dev
```

Build and lint commands:
```bash
npm run lint
npm run build
```

### Backend (Linux / WSL / macOS / Unrestricted Python)
> **Windows Environment Note:** On restricted Windows machines where Application Control blocks compiled `.pyd` extensions (such as `scikit-learn`'s murmurhash extension), run ML training in Google Colab and run backend inference and `pytest` inside a compatible Linux environment (Docker, WSL2, or Render). Locally on Windows you can still run static contract tests via `python -m unittest tests/test_contract_static.py -v`. Do **not** disable Windows security controls.

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Git TLS Troubleshooting (`schannel: SEC_E_UNTRUSTED_ROOT`)
If `git` fails on Windows with `schannel: SEC_E_UNTRUSTED_ROOT` (commonly caused when HTTPS traffic passes through a proxy whose CA file is provided via `GIT_SSL_CAINFO`, which Windows `schannel` ignores), use Git's OpenSSL backend securely without ever disabling `http.sslVerify`:
```powershell
git -c http.sslBackend=openssl ls-remote origin
```

---

## 9. Environment Variables

| Variable | Location | Purpose | Example |
| :--- | :--- | :--- | :--- |
| `VITE_API_BASE_URL` | Frontend (`frontend/.env` / Render) | Base URL of the FastAPI backend | `https://jaundice-ai-api.onrender.com` |
| `ALLOWED_ORIGINS` | Backend (Render env) | Comma-separated allowed CORS origins (no `*` wildcards) | `https://jaundice-ai.onrender.com` |

---

## 10. Deployment Guide (Render)

You can deploy manually or via [render.yaml](file:///d:/Jaundice-AI/render.yaml):

1. **Backend Web Service (Linux / Python):**
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path:** `/health`
   - **Environment Variables:** `PYTHON_VERSION=3.12.10` (compatible with `scikit-learn==1.6.1` & `numpy==2.4.6`) and `ALLOWED_ORIGINS=https://<your-frontend-subdomain>.onrender.com`
2. **Frontend Static Site:**
   - **Root Directory:** `frontend`
   - **Build Command:** `npm install && npm run build`
   - **Publish Directory:** `dist`
   - **Rewrite Rule:** `/*` → `/index.html` (Required so React Router sub-routes like `/assessment` load on direct refresh)
   - **Environment Variable:** `VITE_API_BASE_URL=https://<your-backend-subdomain>.onrender.com`
3. **Post-Deploy Verification:**
   - Confirm `GET <backend>/health` returns `"model_loaded": true`.
   - Submit synthetic lab data from the live frontend and verify `POST <backend>/predict` succeeds without CORS errors.

---

## 11. Testing Guide

- Windows-safe static contract verification: [tests/test_contract_static.py](file:///d:/Jaundice-AI/tests/test_contract_static.py)
- Backend & ML automated test suite (Linux): [tests/test_api_and_model.py](file:///d:/Jaundice-AI/tests/test_api_and_model.py) and [docs/BACKEND_TESTING.md](file:///d:/Jaundice-AI/docs/BACKEND_TESTING.md)
- Frontend unit & API integration tests: [frontend/tests/validation.test.ts](file:///d:/Jaundice-AI/frontend/tests/validation.test.ts), [frontend/tests/predictionApi.test.ts](file:///d:/Jaundice-AI/frontend/tests/predictionApi.test.ts), and [docs/FRONTEND_TESTING.md](file:///d:/Jaundice-AI/docs/FRONTEND_TESTING.md)
- QA Sign-off template: [docs/FINAL_TEST_REPORT_TEMPLATE.md](file:///d:/Jaundice-AI/docs/FINAL_TEST_REPORT_TEMPLATE.md)

---

## 12. Scientific Limitations, Privacy & Security

- **Scientific limitations:** Small historical cohort (`570` deduplicated rows), class imbalance (`406` vs `164`), no prospective clinical validation, and no severity grading. `Selector 2` is not proof of good health.
- **Privacy:** Zero database, zero `localStorage`/`sessionStorage`, zero cookies, and zero analytics tracking. Never enter real patient PII into public demos.
- **Security:** HTTPS in production, strict origin-based CORS, `allow_inf_nan=False` numeric guards, and no internal traceback leakage in API errors.
