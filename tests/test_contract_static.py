"""Windows-safe static contract and model artifact tests (stdlib Python only).

Runs without scikit-learn, pandas, or FastAPI installed, so it can execute
even when Windows Application Control blocks compiled ML extensions.

Run:
    python -m unittest tests/test_contract_static.py -v
"""

import ast
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN_PY = ROOT / "app" / "main.py"
PATIENT_SCHEMA_PY = ROOT / "backend" / "app" / "schemas" / "patient_schema.py"
COMPAT_API_PY = ROOT / "backend" / "app" / "api" / "compatibility.py"
MODEL_PKL = ROOT / "models" / "liver_disease_pipeline.pkl"
FRONTEND_TYPES = ROOT / "frontend" / "src" / "types" / "assessment.ts"
FRONTEND_ILPD = ROOT / "frontend" / "src" / "constants" / "ilpd.ts"

EXPECTED_API_FIELDS = [
    "age",
    "gender",
    "total_bilirubin",
    "direct_bilirubin",
    "alkaline_phosphotase",
    "sgpt",
    "sgot",
    "total_proteins",
    "albumin",
    "ag_ratio",
]

EXPECTED_ILPD_COLUMNS = [
    "Age",
    "Gender",
    "TB",
    "DB",
    "Alkphos",
    "Sgpt",
    "Sgot",
    "TP",
    "ALB",
    "A/G Ratio",
]


class StaticContractTests(unittest.TestCase):
    def test_app_main_syntax_and_schema(self):
        source = MAIN_PY.read_text(encoding="utf-8")
        tree = ast.parse(source)
        route_names = []
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                route_names.append(node.name)

        self.assertIn("home", route_names)
        schema_text = PATIENT_SCHEMA_PY.read_text(encoding="utf-8")
        for field in EXPECTED_API_FIELDS:
            self.assertIn(f"    {field}:", schema_text)
        for col in EXPECTED_ILPD_COLUMNS:
            self.assertIn(f'"{col}"', schema_text)

        self.assertIn("CORSMiddleware", source)
        self.assertNotIn('allow_origins=["*"]', source + schema_text)
        compat_text = COMPAT_API_PY.read_text(encoding="utf-8")
        for route in ('"/health"', '"/predict"', '"/model-info"', '"/countries"', '"/mortality"'):
            self.assertIn(route, compat_text)

    def test_database_and_mortality_import_contracts_exist(self):
        migration = ROOT / "backend" / "alembic" / "versions" / "0002_mortality_statistics.py"
        importer = ROOT / "ml" / "src" / "import_mortality.py"
        import_test = ROOT / "backend" / "tests" / "test_mortality_import.py"
        self.assertTrue(migration.is_file())
        self.assertTrue(importer.is_file())
        self.assertTrue(import_test.is_file())
        migration_text = migration.read_text(encoding="utf-8")
        importer_text = importer.read_text(encoding="utf-8")
        self.assertIn("mortality_statistics", migration_text)
        self.assertIn("import_mortality_csvs", importer_text)

    def test_frontend_matches_backend_fields_and_ilpd_columns(self):
        types_text = FRONTEND_TYPES.read_text(encoding="utf-8")
        ilpd_text = FRONTEND_ILPD.read_text(encoding="utf-8")

        for field in EXPECTED_API_FIELDS:
            self.assertIn(f"{field}:", types_text)
            self.assertIn(f"formKey: '{field}'", ilpd_text)

        for col in EXPECTED_ILPD_COLUMNS:
            self.assertIn(f"datasetColumn: '{col}'", ilpd_text)

    def test_saved_model_artifact_integrity_headers(self):
        self.assertTrue(MODEL_PKL.is_file(), "models/liver_disease_pipeline.pkl is missing")
        raw = MODEL_PKL.read_bytes()
        self.assertGreater(len(raw), 100_000)

        for marker in (
            b"Pipeline",
            b"ColumnTransformer",
            b"SimpleImputer",
            b"StandardScaler",
            b"OneHotEncoder",
            b"RandomForestClassifier",
            b"1.6.1",
        ):
            self.assertIn(marker, raw)

        for col in EXPECTED_ILPD_COLUMNS:
            self.assertTrue(
                re.search(re.escape(col.encode("ascii")), raw),
                f"Expected ILPD column {col!r} in model pickle",
            )


if __name__ == "__main__":
    unittest.main()
