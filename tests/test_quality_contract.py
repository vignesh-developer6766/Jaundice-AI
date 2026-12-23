"""Windows-safe Phase 6 quality and repository contract checks."""

from __future__ import annotations

import ast
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class QualityContractTests(unittest.TestCase):
    def test_phase4_migration_and_import_contract(self):
        migration = ROOT / "backend" / "alembic" / "versions" / "0002_mortality_statistics.py"
        importer = ROOT / "ml" / "src" / "import_mortality.py"
        test_file = ROOT / "backend" / "tests" / "test_mortality_import.py"

        self.assertTrue(migration.is_file())
        self.assertTrue(importer.is_file())
        self.assertTrue(test_file.is_file())

        ast.parse(migration.read_text(encoding="utf-8"))
        ast.parse(importer.read_text(encoding="utf-8"))
        ast.parse(test_file.read_text(encoding="utf-8"))

        migration_text = migration.read_text(encoding="utf-8")
        importer_text = importer.read_text(encoding="utf-8")
        self.assertIn("mortality_statistics", migration_text)
        self.assertIn("uq_mortality_observation", migration_text)
        self.assertIn('"hbv_deaths_2022"', importer_text)
        self.assertIn('"cirrhosis_historical_archive"', importer_text)

    def test_processed_who_data_has_real_source_separated_tables(self):
        processed = ROOT / "data" / "public_health" / "processed"
        required = (
            "public_health_metadata.json",
            "cirrhosis_country_sex_age_2019.csv",
            "cirrhosis_historical_trends.csv",
            "hepatitis_mortality_trends.csv",
            "hbv_deaths_by_country_2022.csv",
        )
        for filename in required:
            self.assertTrue((processed / filename).is_file(), filename)

        metadata = json.loads(
            (processed / "public_health_metadata.json").read_text(encoding="utf-8")
        )
        self.assertIn("World Health Organization", metadata["source"])
        self.assertIn("CC BY 4.0", metadata["license_and_terms"])

    def test_phase6_frontend_no_demo_prediction_fixture_is_used_in_result_flow(self):
        assessment = (ROOT / "frontend" / "src" / "pages" / "AssessmentPage.tsx").read_text(encoding="utf-8")
        results = (ROOT / "frontend" / "src" / "pages" / "ResultsPage.tsx").read_text(encoding="utf-8")
        research_api = (ROOT / "frontend" / "src" / "services" / "researchApi.ts").read_text(encoding="utf-8")

        self.assertIn("submitV1Prediction", assessment)
        self.assertIn("submitShapExplanation", assessment)
        self.assertIn("class_1_probability", results)
        self.assertIn("/api/v1/predict", research_api)
        self.assertNotIn("mockPrediction", assessment)

    def test_python_sources_compile_without_importing_blocked_extensions(self):
        for path in (ROOT / "backend").rglob("*.py"):
            ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
        for path in (ROOT / "ml" / "src").glob("*.py"):
            ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
        for path in (ROOT / "tests").glob("*.py"):
            ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))


if __name__ == "__main__":
    unittest.main()
