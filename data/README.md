# Data Directory

- `raw/ilpd.csv`: Preserved Indian Liver Patient Dataset (UCI ML Repository ID: 225).
- `processed/`: Cleaned, split, and reproducible ILPD artifacts (never leaks test data).
- `public_health/raw/`: Original downloaded public-health mortality dataset(s) with source & license documentation.
- `public_health/processed/`: Reproducibly cleaned country/year/age/gender analytics tables.
- `mortality_statistics`: PostgreSQL/SQLAlchemy table populated by `ml/src/import_mortality.py` from the processed WHO CSV tables.

> Large raw downloads or private datasets must never be committed to GitHub.
