# Database Migrations & Backup Documentation (Phase 3)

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

## 3. PostgreSQL Backup & Restore Strategy
Never store raw hospital patient names, national IDs, or private credentials in `patients`—use coded `patient_code` identifiers.

```bash
# Logical compressed backup
pg_dump --format=custom --no-owner --no-privileges "$DATABASE_URL" -f jaundice_ai_backup.dump

# Restore to an empty target database
pg_restore --clean --if-exists --no-owner --dbname="$TARGET_DATABASE_URL" jaundice_ai_backup.dump
```
