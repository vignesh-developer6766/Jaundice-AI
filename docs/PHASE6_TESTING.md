# Phase 6 — Quality, Test, and Validation Plan

## Test tiers

1. **Windows-safe static tests**
   - `python -m unittest tests/test_contract_static.py -v`
   - `python -m unittest tests/test_quality_contract.py -v`
   - These parse Python, verify route/schema contracts, check migration/import artifacts, and do not import blocked ML extensions.

2. **Linux/Codespaces pytest**
   - `pytest -q`
   - Run all preprocessing, ML, API, validation, database, import, and analytics tests.
   - The test suite requires the pinned Linux dependencies in `requirements.txt` and `ml/requirements.txt`.

3. **Frontend**
   - `npm --prefix frontend test`
   - `npm --prefix frontend run test:ui`
   - `npm --prefix frontend run build`
   - `npm --prefix frontend run lint`

## Required parity checks

- API probability must equal direct inference from the CV-selected pipeline.
- API binary class must use the stored training-derived decision threshold, not `pipeline.predict()`.
- Submitted 10 values must map exactly to the ILPD column order.
- Direct bilirubin must not exceed total bilirubin.
- Internal failures must not return stack traces or filesystem paths.
- Mortality imports must be source-attributed and idempotent.
- No test may claim an untrained or unavailable model is operational.

## Honest validation status

Python packages and model artifacts must be executed in GitHub Codespaces or Google Colab. Do not interpret Windows static checks or frontend tests as evidence that ML training or FastAPI inference passed in Linux.
