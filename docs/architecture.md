# Jaundice AI — System Architecture (Phase 1)

## 1. Overview
Jaundice AI is evolving from a single-model ILPD classification MVP into a modular healthcare research platform aligned with *"An AI-Driven Framework for Jaundice Severity and Patient Mortality Risk Estimation"*.

> **Scientific Boundary:** All predictions are experimental ILPD research outputs, not validated jaundice severity grades, individual mortality predictions, or medical diagnoses.

## 2. Target Three-Module Architecture

```text
React + TypeScript + Vite (frontend/)
        │  HTTPS JSON (VITE_API_BASE_URL)
        ▼
FastAPI Backend (app/main.py -> modular backend/app/)
  ├── Module A: Patient Risk Assessment (LR + RF + XGBoost Soft-Voting Ensemble)
  ├── Module B: Explainable AI (SHAP Global + Individual Feature Contributions)
  └── Module C: Global Mortality Analytics (Real Sourced Public-Health Data)
```

## 3. Existing vs Modular Target Layout (Transition Plan)
- **Preserved Entrypoint:** `app/main.py` and `models/liver_disease_pipeline.pkl` remain live and intact during Phases 1–10 so CI (`ci.yml`) and Render (`render.yaml`) continue working without downtime.
- **ML Workspace (`ml/`):** Holds modular preprocessing, multi-model training, hybrid ensemble, evaluation, SHAP scripts (`ml/src/`), Google Colab notebooks (`ml/notebooks/`), and versioned outputs (`ml/artifacts/`).
- **Data Workspace (`data/`):** Separates raw vs processed ILPD data and independent public-health mortality datasets.
- **Backend Workspace (`backend/app/`):** Gradually introduces `core/`, `schemas/`, `services/`, and `api/` routers before mounting them cleanly in Phase 11.
- **Frontend Workspace (`frontend/src/`):** Adds domain component folders (`dashboard/`, `patient/`, `prediction/`, `explainability/`, `analytics/`) and `hooks/` alongside the existing 7 working pages.
