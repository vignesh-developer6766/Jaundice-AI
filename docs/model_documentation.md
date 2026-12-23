# Model Documentation — Jaundice AI

> **Scientific Scope:** Models predict experimental ILPD binary classes (`Selector 1` = Liver patient, `Selector 2` = Non-liver patient). Model and threshold selection use repeated stratified cross-validation over the 456 training rows; held-out test metrics are generated only after selection.

> **Phase 2 methodology update:** Training code now evaluates tuned candidates with repeated stratified 5-fold CV (3 repeats), selects the decision threshold and experimental probability-band boundaries from repeated out-of-fold training probabilities, reports the requested classification/probability metrics with stratified bootstrap 95% CIs, and compares an always-positive baseline and stacking model. The checked-in model/metrics/SHAP artifacts predate this update; they are legacy results and must not be presented as outputs of the current code. Regenerate artifacts in Linux before deployment or quoting current model results.

### Phase 2 training and evaluation sequence

Run in Codespaces or another supported Linux environment after installing the pinned ML requirements:

```bash
python -m ml.src.train_models --model logistic_regression
python -m ml.src.train_models --model random_forest
python -m ml.src.train_models --model xgboost
python -m ml.src.ensemble
python -m ml.src.stacking
python -m ml.src.evaluate
python -m ml.src.explain
```

The test split is used only by the evaluation and final SHAP-artifact steps. `selected_model.json` records which trained candidate won by repeated-CV mean ROC-AUC and its OOF-derived thresholds; it does not select on test performance. Per-model `*_cv.json` files record repeated-CV summaries, and `metrics.json` plus `evaluation_results.json` record the final comparison.

---

## Model A — Logistic Regression (Phase 3)
- **Pipeline:** `ColumnTransformer` (`median` impute + `StandardScaler` on 9 numeric features; `most_frequent` impute + `OneHotEncoder` on `Gender`) → `SMOTE(random_state=42)` (inside CV training folds only) → `LogisticRegression(max_iter=2000, random_state=42)`
- **Hyperparameter Search (`GridSearchCV`, 5-fold `StratifiedKFold`, `refit="roc_auc"`):**
  - Grid: `C ∈ {0.01, 0.1, 0.5, 1.0, 5.0, 10.0}`, `solver="lbfgs"`
  - Best Parameters: `{"classifier__C": 0.5, "classifier__solver": "lbfgs"}`
  - Training/Tuning Time (WSL2 Linux): `4.3793s`
- **5-Fold Cross-Validation Metrics (Training Split `n=456`, positive class = `Selector 1`):**
  - **ROC-AUC:** `0.7460 ± 0.0533`
  - **Accuracy:** `0.6338 ± 0.0266`
  - **Precision:** `0.8798 ± 0.0500`
  - **Recall:** `0.5662 ± 0.0265`
  - **F1-Score:** `0.6878 ± 0.0215`
- **Artifacts:**
  - Pipeline: [ml/artifacts/models/logistic_regression_pipeline.pkl](file:///d:/Jaundice-AI/ml/artifacts/models/logistic_regression_pipeline.pkl)
  - CV Summary: [ml/artifacts/metrics/logistic_regression_cv.json](file:///d:/Jaundice-AI/ml/artifacts/metrics/logistic_regression_cv.json)


---

## Model B — Random Forest (Phase 4)
- **Pipeline:** `ColumnTransformer` → `SMOTE(random_state=42)` (inside CV training folds only) → `RandomForestClassifier(random_state=42)`
- **Hyperparameter Search (`GridSearchCV`, 5-fold `StratifiedKFold`, `refit="roc_auc"`):**
  - Grid: `n_estimators ∈ {100, 200}`, `max_depth ∈ {None, 6, 10}`, `min_samples_split ∈ {2, 5, 10}`, `min_samples_leaf ∈ {1, 2, 4}`
  - Best Parameters: `{"classifier__max_depth": 10, "classifier__min_samples_leaf": 2, "classifier__min_samples_split": 10, "classifier__n_estimators": 100}`
  - Training/Tuning Time (WSL2 Linux): `20.3626s`
- **5-Fold Cross-Validation Metrics (Training Split `n=456`, positive class = `Selector 1`):**
  - **ROC-AUC:** `0.7384 ± 0.0570`
  - **Accuracy:** `0.6821 ± 0.0538`
  - **Precision:** `0.8155 ± 0.0452`
  - **Recall:** `0.7169 ± 0.0408`
  - **F1-Score:** `0.7627 ± 0.0396`
- **Artifacts:**
  - Pipeline: [ml/artifacts/models/random_forest_pipeline.pkl](file:///d:/Jaundice-AI/ml/artifacts/models/random_forest_pipeline.pkl)
  - CV Summary: [ml/artifacts/metrics/random_forest_cv.json](file:///d:/Jaundice-AI/ml/artifacts/metrics/random_forest_cv.json)


---

## Model C — XGBoost (Phase 5)
- **Pipeline:** `ColumnTransformer` → `SMOTE(random_state=42)` (inside CV training folds only) → `XGBClassifier(eval_metric="logloss", random_state=42)`
- **Hyperparameter Search (`GridSearchCV`, 5-fold `StratifiedKFold`, `refit="roc_auc"`):**
  - Grid: `n_estimators ∈ {100, 200}`, `max_depth ∈ {3, 5}`, `learning_rate ∈ {0.03, 0.1}`, `subsample ∈ {0.8, 1.0}`, `colsample_bytree ∈ {0.8, 1.0}`
  - Best Parameters: `{"classifier__colsample_bytree": 1.0, "classifier__learning_rate": 0.03, "classifier__max_depth": 3, "classifier__n_estimators": 200, "classifier__subsample": 0.8}`
  - Training/Tuning Time (WSL2 Linux): `5.9715s`
- **5-Fold Cross-Validation Metrics (Training Split `n=456`, positive class = `Selector 1`):**
  - **ROC-AUC:** `0.7361 ± 0.0648`
  - **Accuracy:** `0.6952 ± 0.0519`
  - **Precision:** `0.8303 ± 0.0447`
  - **Recall:** `0.7200 ± 0.0382`
  - **F1-Score:** `0.7710 ± 0.0389`
- **Artifacts:**
  - Pipeline: [ml/artifacts/models/xgboost_pipeline.pkl](file:///d:/Jaundice-AI/ml/artifacts/models/xgboost_pipeline.pkl)
  - CV Summary: [ml/artifacts/metrics/xgboost_cv.json](file:///d:/Jaundice-AI/ml/artifacts/metrics/xgboost_cv.json)


---

## Model D — Hybrid Soft-Voting Ensemble (Phase 6)
- **Architecture:** `ColumnTransformer` → `SMOTE(random_state=42)` (inside CV training folds only) → `VotingClassifier(voting="soft")` combining the tuned Logistic Regression, Random Forest, and XGBoost estimators.
- **Weight Verification (Proportional to 5-Fold CV ROC-AUC):**
  - `logistic_regression`: `0.7460 / 2.2205 = 0.3360` (`0.34` rounded to 2 d.p.)
  - `random_forest`: `0.7384 / 2.2205 = 0.3325` (`0.33` rounded to 2 d.p.)
  - `xgboost`: `0.7361 / 2.2205 = 0.3315` (`0.33` rounded to 2 d.p.)
  - **Comparison with paper's stated weights (`0.34 / 0.33 / 0.33`):** Reproduced cleanly when rounded to 2 decimal places (`matches_paper_rounded_2dp: true`); exact unrounded weights `[0.3360, 0.3325, 0.3315]` are used in the ensemble.
- **Training & 5-Fold CV Time (WSL2 Linux):** `3.6593s`
- **5-Fold Cross-Validation Metrics (Training Split `n=456`, positive class = `Selector 1`):**
  - **ROC-AUC:** `0.7449 ± 0.0588`
  - **Accuracy:** `0.6777 ± 0.0483`
  - **Precision:** `0.8461 ± 0.0478`
  - **Recall:** `0.6708 ± 0.0331`
  - **F1-Score:** `0.7480 ± 0.0366`
- **Artifacts:**
  - Pipeline: [ml/artifacts/models/hybrid_ensemble_pipeline.pkl](file:///d:/Jaundice-AI/ml/artifacts/models/hybrid_ensemble_pipeline.pkl)
  - CV Summary: [ml/artifacts/metrics/hybrid_ensemble_cv.json](file:///d:/Jaundice-AI/ml/artifacts/metrics/hybrid_ensemble_cv.json)


---

## Held-Out Test Set Evaluation Comparison (Phase 7, `n=114`: 81 Selector 1, 33 Selector 2)

| Model | 5-Fold CV ROC-AUC | Test Acc | Test Prec | Test Rec | Test F1 | Test ROC-AUC | Test PR-AUC | TP / TN / FP / FN |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Logistic Regression | `0.7460` | `0.6491` | `0.9184` | `0.5556` | `0.6923` | `0.7871` | `0.9143` | `45 / 29 / 4 / 36` |
| Random Forest | `0.7384` | `0.6754` | `0.8548` | `0.6543` | `0.7413` | `0.7310` | `0.8947` | `53 / 24 / 9 / 28` |
| XGBoost | `0.7361` | `0.5877` | `0.7429` | `0.6420` | `0.6887` | `0.7048` | `0.8825` | `52 / 15 / 18 / 29` |
| Hybrid Soft-Voting Ensemble | `0.7449` | `0.6491` | `0.8596` | `0.6049` | `0.7101` | `0.7228` | `0.8920` | `49 / 25 / 8 / 32` |

### Research Paper Confusion Matrix Verification
- **Paper-stated confusion matrix (`n=114`):** `TP = 64, TN = 22, FP = 11, FN = 17`
- **Actual calculated metrics from that matrix:** Accuracy `0.7544` (`75.44%`), Precision `0.8533` (`85.33%`), Recall `0.7901` (`79.01%`), F1 `0.8205` (`82.05%`)
- **Paper-claimed metrics:** Accuracy `92.00%`, Precision `92.00%`, Recall `91.80%`, F1 `91.90%`
- **Audit Conclusion:** The paper's claimed `~92%` metrics are mathematically inconsistent with its own confusion matrix and are **never** copied into the application UI.

### Generated Evaluation Artifacts
- [ml/artifacts/metrics/model_comparison.csv](file:///d:/Jaundice-AI/ml/artifacts/metrics/model_comparison.csv)
- [ml/artifacts/metrics/evaluation_results.json](file:///d:/Jaundice-AI/ml/artifacts/metrics/evaluation_results.json)
- [ml/artifacts/metadata/model_metadata.json](file:///d:/Jaundice-AI/ml/artifacts/metadata/model_metadata.json)
- Plots in `ml/artifacts/plots/`: `confusion_matrices.png`, `roc_comparison.png`, `pr_comparison.png`, `feature_importance.png`


---

## SHAP Explainability (Phase 8)
- **Method:** `shap.ExactExplainer` explaining the complete **Hybrid Soft-Voting Ensemble** in `Selector 1` (class index `1`) probability space (`voting.predict_proba(X)[:, 1]`), using a deterministic `50`-row training background (`shap_background.npy`).
- **One-Hot Aggregation:** Because Shapley values are additive, `Gender_Female` and `Gender_Male` Shapley values are summed into `Gender`, yielding clean 10-feature attributions while preserving exact probability additivity (`max_additivity_error = 3.66e-15` across all `114` test records).
- **Global Mean `|SHAP|` Rankings (`n=114`, `base_value = 0.624187`):**
  1. `DB` (`0.071084`)
  2. `Sgpt` (`0.057634`)
  3. `TP` (`0.049514`)
  4. `ALB` (`0.042499`)
  5. `Alkphos` (`0.042374`)
  6. `Age` (`0.040521`)
  7. `TB` (`0.031676`)
  8. `Sgot` (`0.029081`)
  9. `A/G Ratio` (`0.015869`)
  10. `Gender` (`0.003228`)
- **Scientific Caveat:** SHAP feature contributions measure model sensitivity only and never prove medical causation.
- **Artifacts:** [ml/src/explain.py](file:///d:/Jaundice-AI/ml/src/explain.py), [shap_global_summary.json](file:///d:/Jaundice-AI/ml/artifacts/metadata/shap_global_summary.json), [shap_background.npy](file:///d:/Jaundice-AI/ml/artifacts/metadata/shap_background.npy), [shap_summary.png](file:///d:/Jaundice-AI/ml/artifacts/plots/shap_summary.png), [shap_bar.png](file:///d:/Jaundice-AI/ml/artifacts/plots/shap_bar.png), [06_shap_explainability.ipynb](file:///d:/Jaundice-AI/ml/notebooks/06_shap_explainability.ipynb).
