# Backend & ML Testing Documentation

This guide explains how to verify the FastAPI backend (`app/main.py`) and the trained scikit-learn pipeline (`models/liver_disease_pipeline.pkl`) in a compatible Linux environment (local Linux, WSL2, Docker, CI, or Render shell).

> **Windows Note:** Do not disable Windows Application Control if compiled `scikit-learn` extensions are blocked locally. Run `pytest` on Linux or verify live endpoints against the Linux Render deployment.

---

## 1. Prerequisites (Linux)

```bash
pip install -r requirements-dev.txt
```

## 2. Automated Test Commands

From the repository root:

```bash
# Windows-safe static contract & pickle header verification (stdlib Python only)
python -m unittest tests/test_contract_static.py -v

# Full FastAPI, ML, SHAP, WHO Analytics, DB, Auth, PDF, CV, Assistant & E2E test suite (Linux / WSL2 / Render)
python -m pytest -v tests/ backend/tests/
```

---

## 3. Covered Backend & ML Test Cases

### A. API Routes & Contract (`FastAPI TestClient`)
1. **`GET /`**: Returns HTTP `200`, `project == "Jaundice AI"`, `version == "1.0.0"`.
2. **`GET /health`**: Returns HTTP `200`, `application == "Jaundice AI"`, and boolean `model_loaded` (`status == "Healthy"` when loaded, `"Degraded"` when `model is None`).
3. **`POST /predict` (Valid Synthetic Input)**: Returns HTTP `200` with `prediction` in `[1, 2]`, matching `result` string, and `message` disclaimer (no `predict_proba` or extra risk score fields).
4. **Gender Normalization & Validation**:
   - Accepts `"male"`, `" FEMALE "` (trimmed + title-cased).
   - Rejects `"Other"` or `""` with HTTP `400` (`"Gender must be Male or Female."`).
5. **Pydantic Validation (`HTTP 422`)**:
   - Missing required fields.
   - `age <= 0` or `age > 120` or non-integer age (`45.5`).
   - Negative lab values (`total_bilirubin: -0.1`, etc.).
   - Non-numeric string values (`"abc"`).
   - `NaN` / `Infinity` payloads.
6. **Model Unavailable (`HTTP 503`)**:
   - When `app.main.model` is `None`, `POST /predict` returns HTTP `503` without crashing.
7. **Safe Internal Error Handling (`HTTP 500`)**:
   - When `model.predict` raises an unexpected exception, `POST /predict` returns HTTP `500` with generic message `"An internal error occurred while generating the prediction."` and does **not** leak stack traces or file paths.
8. **CORS Policy**:
   - Preflight `OPTIONS /predict` from an allowed origin (`http://localhost:5173`) returns `Access-Control-Allow-Origin`.
   - Disallowed origin (`https://untrusted.example`) does not receive `Access-Control-Allow-Origin`.

### B. ML Pipeline Verification (`models/liver_disease_pipeline.pkl`)
1. **Model Loads**: `joblib.load("models/liver_disease_pipeline.pkl")` succeeds under `scikit-learn==1.6.1`.
2. **Feature Names & Order**: Preprocessor `ColumnTransformer` expects the exact 10 ILPD columns (`Age`, `Gender`, `TB`, `DB`, `Alkphos`, `Sgpt`, `Sgot`, `TP`, `ALB`, `A/G Ratio`).
3. **Direct vs API Parity**: `POST /predict` output matches `int(model.predict(df)[0])` directly.
4. **Missing `A/G Ratio` Handling in Pipeline**: Pipeline's internal `SimpleImputer(strategy="median")` handles missing `NaN` when invoked directly.
5. **Both Classes Handled**: Synthetic inputs representing lower-enzyme and elevated-bilirubin profiles produce valid `1` or `2` integer outputs without runtime errors.

---

## 4. Manual Smoke Check Against Live Render URL

```bash
curl -s https://<your-backend>.onrender.com/health
curl -s -X POST https://<your-backend>.onrender.com/predict \
  -H "Content-Type: application/json" \
  -d '{"age":52,"gender":"Male","total_bilirubin":3.4,"direct_bilirubin":1.6,"alkaline_phosphotase":280,"sgpt":78,"sgot":92,"total_proteins":6.2,"albumin":2.9,"ag_ratio":0.88}'
```
