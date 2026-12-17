# Dataset Documentation — Indian Liver Patient Dataset (ILPD)

> **Scientific Note:** ILPD provides binary patient classification labels (`Selector 1` = Liver patient, `Selector 2` = Non-liver patient). It does **not** contain jaundice severity grades or patient mortality outcomes.

---

## 1. Source & Acquisition
- **Dataset:** Indian Liver Patient Dataset (ILPD)
- **Repository:** UCI Machine Learning Repository (Dataset ID: `225`)
- **Preserved Raw File:** [data/raw/ilpd.csv](file:///d:/Jaundice-AI/data/raw/ilpd.csv)
- **Raw Dimensions:** `583` records × `11` columns (`10` input features + `1` target `Selector`)

---

## 2. Schema & Feature Dictionary

| Column | Role | Type | Unit | Missing (Raw) |
| :--- | :--- | :--- | :--- | :--- |
| `Age` | Input Feature | `int64` | years | 0 |
| `Gender` | Input Feature | `object` (`Male` / `Female`) | category | 0 |
| `TB` | Input Feature | `float64` (Total Bilirubin) | mg/dL | 0 |
| `DB` | Input Feature | `float64` (Direct Bilirubin) | mg/dL | 0 |
| `Alkphos` | Input Feature | `int64` (Alkaline Phosphatase) | IU/L | 0 |
| `Sgpt` | Input Feature | `int64` (Alamine Aminotransferase / ALT) | IU/L | 0 |
| `Sgot` | Input Feature | `int64` (Aspartate Aminotransferase / AST) | IU/L | 0 |
| `TP` | Input Feature | `float64` (Total Proteins) | g/dL | 0 |
| `ALB` | Input Feature | `float64` (Albumin) | g/dL | 0 |
| `A/G Ratio` | Input Feature | `float64` (Albumin/Globulin Ratio) | ratio | 4 |
| `Selector` | Target | `int64` (`1` = Liver patient, `2` = Non-liver patient) | class | 0 |

---

## 3. Data Cleaning & Class Imbalance
- **Duplicate Removal:** `13` exact duplicate rows are dropped via `deduplicate_ilpd`, leaving **`570`** unique records.
- **Target Distribution (after deduplication):**
  - `Selector 1` (Liver patient): **`406`** (~71.2%)
  - `Selector 2` (Non-liver patient): **`164`** (~28.8%)
- **Binary Encoding Helper:** For models requiring `{0, 1}` targets (such as XGBoost) and positive-class ROC-AUC, `Selector 1 → 1` and `Selector 2 → 0`, then decoded back to `{1, 2}` for API parity.

---

## 4. Zero-Leakage Splitting, Preprocessing & SMOTE
Implemented in [ml/src/preprocessing.py](file:///d:/Jaundice-AI/ml/src/preprocessing.py):
1. **Stratified 80/20 Split (`random_state=42`):**
   - Training split: **`456`** rows (`325` Selector 1 / `131` Selector 2)
   - Held-out test split: **`114`** rows (`81` Selector 1 / `33` Selector 2)
   - Held-out test data is never touched during imputation, scaling, SMOTE, or hyperparameter tuning.
2. **`ColumnTransformer` Preprocessing:**
   - Numeric (`9` columns): `SimpleImputer(strategy="median")` → `StandardScaler()`
   - Categorical (`Gender`): `SimpleImputer(strategy="most_frequent")` → `OneHotEncoder(handle_unknown="ignore", sparse_output=False)`
3. **Training-Only SMOTE (`imblearn.pipeline.Pipeline`):**
   - SMOTE is placed **inside** the `imblearn.pipeline.Pipeline` after `preprocessor` so every cross-validation fold fits imputation/scaling and resamples synthetic minority points strictly inside its own training fold (`{0: 325, 1: 325}` on the full training split), leaving validation and test splits unresampled.
