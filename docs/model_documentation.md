# Model Documentation — Jaundice AI

> **Scientific Scope:** Models predict experimental ILPD binary classes (`Selector 1` = Liver patient, `Selector 2` = Non-liver patient). Held-out test metrics are withheld until Phase 7 final evaluation so model selection relies strictly on 5-fold cross-validation over the 456 training rows.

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
