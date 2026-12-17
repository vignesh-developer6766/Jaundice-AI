# Jaundice AI — Final Project QA & Test Report Template

**Date:** `YYYY-MM-DD`  
**Tester:** `<Name>`  
**Environment:** Local / Render Production  
**Frontend URL:** `<URL>`  
**Backend URL:** `<URL>`  

---

## 1. Automated Verification Summary

| Suite | Command | Environment | Result | Notes |
| :--- | :--- | :--- | :--- | :--- |
| Frontend TypeScript + Build | `npm run build` | Windows / CI | `[PASS / FAIL]` | |
| Frontend Linter | `npm run lint` | Windows / CI | `[PASS / FAIL]` | |
| Frontend Unit Tests | `npm test` | Node 24+ | `[PASS / FAIL]` | |
| Backend & ML Pytest | `python -m pytest -v tests/test_api_and_model.py` | Linux / Render | `[PASS / FAIL]` | |

---

## 2. Live End-to-End Integration Checks

| Check | Expected Outcome | Observed Outcome | Status |
| :--- | :--- | :--- | :--- |
| `GET /health` | HTTP 200, `"model_loaded": true` | | `[PASS / FAIL]` |
| CORS Preflight | Allowed origin succeeds; unknown origin blocked | | `[PASS / FAIL]` |
| Synthetic `POST /predict` | Valid `prediction` (`1` or `2`) & `result` rendered on `/results` | | `[PASS / FAIL]` |
| Disclaimer Visibility | Scientific disclaimer shown on every prediction result | | `[PASS / FAIL]` |
| Invalid Input (`422` / `400`) | Safe validation message shown, no stack trace leaked | | `[PASS / FAIL]` |
| Zero Storage Check | `localStorage` & `sessionStorage` empty after submit | | `[PASS / FAIL]` |

---

## 3. Scientific Evaluation vs Software QA Distinction

- **Software QA Status:** Covers UI responsiveness, accessibility, validation, API error handling, CORS, and pipeline execution.
- **Scientific/Clinical Status:** Model uses historical UCI ILPD (`570` deduplicated rows, `406/164` class split). Test metrics from `01_data_exploration.ipynb` (`Random Forest`: Accuracy `0.6754`, F1 `0.7886` on 114 test rows) do **not** constitute clinical validation. Passing software tests does not validate diagnostic accuracy.

---

## 4. Known Issues / Sign-Off

- **Unresolved Issues:** `<List any remaining blockers or environment notes>`
- **Final Recommendation:** `[APPROVED / CHANGES REQUIRED]`
