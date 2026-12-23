"""Import processed WHO public-health mortality CSV data into SQLAlchemy/PostgreSQL."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from backend.app.database.session import Base, create_engine_for_url, get_session_factory
from backend.app.models.entities import MortalityStatistic

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_PROCESSED_DIR = ROOT_DIR / "data" / "public_health" / "processed"

CSV_SOURCES = (
    (
        "cirrhosis_2019",
        "cirrhosis_country_sex_age_2019.csv",
        "cirrhosis",
    ),
    (
        "cirrhosis_historical_archive",
        "cirrhosis_historical_trends.csv",
        "cirrhosis_archive",
    ),
    (
        "hepatitis_mortality_trends",
        "hepatitis_mortality_trends.csv",
        "hepatitis",
    ),
    (
        "hbv_deaths_2022",
        "hbv_deaths_by_country_2022.csv",
        "hbv",
    ),
)


def _clean_optional(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


def import_mortality_csvs(
    *,
    database_url: str,
    processed_dir: Path = DEFAULT_PROCESSED_DIR,
) -> dict[str, int]:
    """Atomically replace source indicators present in the processed directory."""
    processed_dir = processed_dir.resolve()
    metadata_path = processed_dir / "public_health_metadata.json"
    if not metadata_path.is_file():
        raise FileNotFoundError("public_health_metadata.json is missing")

    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    source = str(metadata.get("source", "World Health Organization Global Health Observatory"))
    download_date = str(metadata.get("processed_at_utc", "unknown")[:10])

    if database_url.startswith("postgres://"):
        database_url = "postgresql://" + database_url[len("postgres://") :]

    engine = create_engine_for_url(database_url)
    Base.metadata.create_all(bind=engine)
    factory = get_session_factory(database_url)

    counts: dict[str, int] = {}
    with factory() as db:
        try:
            for dataset_key, filename, kind in CSV_SOURCES:
                csv_path = processed_dir / filename
                if not csv_path.is_file():
                    raise FileNotFoundError(f"Required mortality CSV is missing: {filename}")

                dataset_meta = metadata["datasets"][dataset_key]
                indicator_code = str(dataset_meta["indicator_code"])
                indicator_title = str(dataset_meta["title"])
                unit = str(dataset_meta["unit"])

                db.query(MortalityStatistic).filter(
                    MortalityStatistic.indicator_code == indicator_code
                ).delete(synchronize_session=False)

                imported = 0
                with csv_path.open("r", encoding="utf-8", newline="") as handle:
                    for row in csv.DictReader(handle):
                        if kind in ("cirrhosis", "cirrhosis_archive"):
                            country_code = _clean_optional(row.get("country_code"))
                            country_name = _clean_optional(row.get("country_name"))
                            region = _clean_optional(row.get("region"))
                            spatial_type = None
                            spatial_code = None
                            spatial_name = None
                            sex = _clean_optional(row.get("sex"))
                            age_group = _clean_optional(row.get("age_group"))
                            value = row.get("rate_per_100k")
                        elif kind == "hepatitis":
                            country_code = None
                            country_name = None
                            region = None
                            spatial_type = _clean_optional(row.get("spatial_type"))
                            spatial_code = _clean_optional(row.get("spatial_code"))
                            spatial_name = _clean_optional(row.get("spatial_name"))
                            sex = None
                            age_group = None
                            value = row.get("rate_per_100k")
                        else:
                            country_code = _clean_optional(row.get("country_code"))
                            country_name = _clean_optional(row.get("country_name"))
                            region = _clean_optional(row.get("region"))
                            spatial_type = None
                            spatial_code = None
                            spatial_name = None
                            sex = None
                            age_group = None
                            value = row.get("deaths")

                        if value is None or value.strip() == "":
                            continue
                        numeric_value = float(value)
                        year = int(row["year"])
                        db.add(
                            MortalityStatistic(
                                indicator_code=indicator_code,
                                indicator_title=indicator_title,
                                unit=unit,
                                source=source,
                                download_date=download_date,
                                country_code=country_code,
                                country_name=country_name,
                                region=region,
                                spatial_type=spatial_type,
                                spatial_code=spatial_code,
                                spatial_name=spatial_name,
                                year=year,
                                sex=sex,
                                age_group=age_group,
                                value=numeric_value,
                            )
                        )
                        imported += 1

                counts[indicator_code] = imported
            db.commit()
        except Exception:
            db.rollback()
            raise
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Import processed WHO mortality CSV files into the database")
    parser.add_argument("--database-url", required=True, help="SQLAlchemy database URL")
    parser.add_argument("--processed-dir", type=Path, default=DEFAULT_PROCESSED_DIR)
    args = parser.parse_args()

    counts = import_mortality_csvs(
        database_url=args.database_url,
        processed_dir=args.processed_dir,
    )
    print(json.dumps({"imported": counts, "total": sum(counts.values())}, indent=2))


if __name__ == "__main__":
    main()
