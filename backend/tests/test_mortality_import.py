"""Database import tests for processed WHO mortality CSV tables."""

from pathlib import Path

from backend.app.database.session import get_session_factory
from backend.app.models.entities import MortalityStatistic
from ml.src.import_mortality import DEFAULT_PROCESSED_DIR, import_mortality_csvs


def test_mortality_import_is_idempotent_and_source_attributed(tmp_path: Path):
    db_file = tmp_path / "mortality.db"
    database_url = f"sqlite:///{db_file.as_posix()}"

    first = import_mortality_csvs(
        database_url=database_url,
        processed_dir=DEFAULT_PROCESSED_DIR,
    )
    second = import_mortality_csvs(
        database_url=database_url,
        processed_dir=DEFAULT_PROCESSED_DIR,
    )

    assert first == second
    assert sum(first.values()) > 0

    factory = get_session_factory(database_url)
    with factory() as db:
        rows = db.query(MortalityStatistic).all()
        assert len(rows) == sum(first.values())
        assert {row.indicator_code for row in rows} == {
            "SA_0000001457",
            "SA_0000001457_ARCHIVED",
            "HEPATITIS_DEATHS_RATE",
            "HEPATITIS_HBV_DEATHS_NUM",
        }
        assert all(row.source.startswith("World Health Organization") for row in rows)
        assert all(row.download_date != "unknown" for row in rows)
        assert all(row.value >= 0 for row in rows)


def test_mortality_import_requires_metadata(tmp_path: Path):
    try:
        import_mortality_csvs(
            database_url=f"sqlite:///{(tmp_path / 'missing.db').as_posix()}",
            processed_dir=tmp_path,
        )
    except FileNotFoundError as exc:
        assert "public_health_metadata.json" in str(exc)
    else:
        raise AssertionError("Missing metadata should fail clearly")
