# Database Migrations & Backup Documentation (Phase 3–4)

## 1. Supported Databases
- **Production (Render):** Managed PostgreSQL configured via `DATABASE_URL` (`postgres://` URIs are automatically normalized to `postgresql://`).
- **Local Linux / WSL2 Development:** Falls back to SQLite (`jaundice_ai_dev.db`, excluded from Git via `.gitignore`) when `DATABASE_URL` is unset.

## 2. Running Alembic Migrations
From the repository root in Linux / WSL2:

```bash
# Apply all schema migrations
alembic -c backend/alembic.ini upgrade head

# Inspect current revision
alembic -c backend/alembic.ini current

# Roll back one migration if needed (non-destructive review first)
alembic -c backend/alembic.ini downgrade -1
```

## 3. Importing Public-Health Mortality Statistics

The import is source-attributed and idempotent: each processed WHO indicator is replaced by its current CSV rows, so repeated deploy/import runs do not duplicate observations.

```bash
python ml/src/import_mortality.py --database-url "$DATABASE_URL"
```

For a custom processed-data directory:

```bash
python ml/src/import_mortality.py --database-url "$DATABASE_URL" --processed-dir data/public_health/processed
```

The table stores indicator code/title/unit, WHO source attribution, download date, country/spatial dimensions, year, sex, age, and numeric value. It is not used to infer individual prognosis or clinical jaundice severity.

Render runs the migration and import before starting FastAPI.

## 4. PostgreSQL Backup & Restore Strategy
Never store raw hospital patient names, national IDs, or private credentials in `patients`—use coded `patient_code` identifiers.

```bash
# Logical compressed backup
pg_dump --format=custom --no-owner --no-privileges "$DATABASE_URL" -f jaundice_ai_backup.dump

# Restore to an empty target database
pg_restore --clean --if-exists --no-owner --dbname="$TARGET_DATABASE_URL" jaundice_ai_backup.dump
```
