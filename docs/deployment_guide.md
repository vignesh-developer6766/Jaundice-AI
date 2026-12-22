# Jaundice AI — Render & GitHub Deployment Guide

> **Honest Status Note:** This guide documents the verified [render.yaml](file:///d:/Jaundice-AI/render.yaml) multi-service Render blueprint (PostgreSQL + FastAPI API + React Static Site) and mandatory post-deploy verification steps. Do **not** declare a live Render deployment verified until `/api/v1/health`, `/api/v1/predict`, `/api/v1/explain`, `/api/v1/analytics/overview`, authenticated persistence, and `/api/v1/assistant/status` have actually been tested against the deployed URLs.

---

## 1. Pre-Deployment Checklist

1. **Secrets & Environment Audit:**
   - Confirm [`.gitignore`](file:///d:/Jaundice-AI/.gitignore) excludes `.env`, `frontend/.env`, `*.db`, `*.sqlite3`, `frontend/dist/`, `node_modules/`, and `venv/`.
   - Never commit secrets, JWT signing keys, LLM API keys, or local `.env` files; commit only [`.env.example`](file:///d:/Jaundice-AI/.env.example) and [`frontend/.env.example`](file:///d:/Jaundice-AI/frontend/.env.example).
2. **Required ML & Public-Health Artifacts Included in Git:**
   - Baseline artifact: [`models/liver_disease_pipeline.pkl`](file:///d:/Jaundice-AI/models/liver_disease_pipeline.pkl)
   - Ensemble & SHAP artifacts: `ml/artifacts/models/*.pkl`, `ml/artifacts/metadata/model_metadata.json`, `ml/artifacts/metrics/evaluation_results.json`, `ml/artifacts/metadata/shap_background.npy`, `ml/artifacts/metadata/shap_global_summary.json`
   - Cleaned WHO GHO tables: `data/public_health/processed/*.csv` and `public_health_metadata.json`
   - Database migrations: `backend/alembic.ini` and `backend/alembic/versions/*.py`
3. **CI / Linux Verification:**
   - [`.github/workflows/ci.yml`](file:///d:/Jaundice-AI/.github/workflows/ci.yml) runs Python `3.12` on `ubuntu-latest` (`90` pytest tests + static contract checks) alongside Node `24` (`23` Node API/validation tests, `6` Vitest + React Testing Library tests, `oxlint`, and `tsc -b && vite build`).

---

## 2. GitHub Workflow (Handling Restricted Windows TLS Safely)

If `git push` on Windows encounters `schannel: SEC_E_UNTRUSTED_ROOT (0x80090325)` behind an HTTPS proxy/corporate CA, switch Git's TLS backend to OpenSSL **without disabling certificate verification**:

```powershell
# Inspect remote securely without altering sslVerify
git -c http.sslBackend=openssl ls-remote origin

# Push main securely using OpenSSL CA store
git -c http.sslBackend=openssl push origin main
```

*(Never set `git config --global http.sslVerify false`.)*

---

## 3. Deploying on Render (Blueprint [`render.yaml`](file:///d:/Jaundice-AI/render.yaml))

### A. Managed PostgreSQL (`jaundice-ai-db`)
- Provisioned automatically by the `databases:` block in [`render.yaml`](file:///d:/Jaundice-AI/render.yaml) (`jaundice_ai`).
- `DATABASE_URL` is injected into `jaundice-ai-api` via `fromDatabase` (backend config automatically normalizes legacy `postgres://` prefixes to `postgresql://`).

### B. Backend Linux Web Service (`jaundice-ai-api`)
- **Runtime:** Python (`PYTHON_VERSION=3.12.10`)
- **Build Command:**
  ```bash
  pip install -r requirements.txt
  ```
- **Start Command:**
  ```bash
  alembic -c backend/alembic.ini upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT
  ```
  *(Runs schema migrations against PostgreSQL cleanly before serving legacy `/`, `/health`, `/predict` and unified `/api/v1/*` routes.)*
- **Health Check Path:** `/health` (and `/api/v1/health`)
- **Environment Variables:**
  - `DATABASE_URL`: Auto-wired from `jaundice-ai-db`
  - `JWT_SECRET_KEY`: Auto-generated 256-bit secret by Render (`generateValue: true`)
  - `ALLOWED_ORIGINS`: Set to exact deployed frontend URL, e.g. `https://jaundice-ai-frontend.onrender.com` (never `*`)
  - `LLM_PROVIDER`, `LLM_API_KEY`, `LLM_MODEL` *(Optional)*: Leave `LLM_PROVIDER=none` to use verified educational glossary fallback, or configure `openai` / `gemini` strictly via server env vars.

### C. Frontend Static Site (`jaundice-ai-frontend`)
- **Root Directory:** `frontend`
- **Build Command:**
  ```bash
  npm install && npm run build
  ```
- **Publish Directory:** `dist`
- **Rewrite Rule:** `/*` → `/index.html` (required for React Router paths such as `/assessment`, `/results`, `/explainability`, `/eye-analysis`, `/analytics`, `/history`, `/reports`, `/assistant`, `/settings`).
- **Environment Variable:**
  - `VITE_API_BASE_URL`: Set to your deployed Render backend URL, e.g. `https://jaundice-ai-api.onrender.com` (no trailing slash).

> **Build Order:** Deploy `jaundice-ai-db` + `jaundice-ai-api` first so you have the backend URL, set `VITE_API_BASE_URL` on `jaundice-ai-frontend` and build it, then set `ALLOWED_ORIGINS` on `jaundice-ai-api` to the exact frontend URL.

---

## 4. Mandatory Post-Deploy Live Smoke Verification

1. `GET https://<backend>/api/v1/health` → confirm `"status": "Healthy"`, all 4 `research_models_loaded` values `true`, `"shap_ready": true`, and `"analytics_data_available": true`.
2. Open the deployed Frontend URL → confirm top/sidebar status shows `API, Ensemble & WHO Ready`.
3. Submit synthetic values on **Patient Assessment** → verify `200 OK` on `/api/v1/predict` and `/api/v1/explain`, exact unshifted input echo on `/results`, and SHAP waterfall rendering.
4. Generate a **PDF Report**, check **Eye Image Analysis** (`trained_model_available: false` gate), query **AI Health Assistant** (educational response + safety refusal), and open **Global Analytics** without browser console or CORS errors.
5. Verify authenticated **Patient History** (`register` / `login` / `create patient` / longitudinal save) persists across refreshes via Render PostgreSQL.
