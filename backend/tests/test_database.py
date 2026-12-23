"""Automated Phase 3 database schema, Alembic migration, ORM relationship, and seeding tests."""

from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
import pytest

from backend.app.core.security import hash_password
from backend.app.database.session import (
    check_db_connectivity,
    create_engine_for_url,
    get_session_factory,
    init_db,
    seed_model_versions,
)
from backend.app.models.entities import (
    Assessment,
    AuditLog,
    GeneratedReport,
    ModelVersion,
    Patient,
    Prediction,
    User,
)

EXPECTED_TABLES = {
    "users",
    "patients",
    "assessments",
    "model_versions",
    "predictions",
    "generated_reports",
    "audit_logs",
    "mortality_statistics",
}


def test_alembic_upgrade_head_creates_all_7_tables(tmp_path: Path):
    db_file = tmp_path / "alembic_verify.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    alembic_cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(alembic_cfg, "head")

    engine = create_engine_for_url(db_url)
    inspector = inspect(engine)
    assert EXPECTED_TABLES.issubset(set(inspector.get_table_names()))


def test_orm_crud_relationships_constraints_and_seeding(tmp_path: Path):
    db_url = f"sqlite:///{(tmp_path / 'orm_verify.db').as_posix()}"
    init_db(db_url)
    factory = get_session_factory(db_url)

    with factory() as db:
        assert check_db_connectivity(db) is True

        inserted = seed_model_versions(db)
        assert inserted == 4
        assert seed_model_versions(db) == 0  # idempotent

        user = User(
            email="clinician@example.org",
            full_name="Dr. Sample Clinician",
            hashed_password=hash_password("SecurePass123!"),
            role="clinician",
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        patient = Patient(
            user_id=user.id,
            patient_code="PAT-001",
            display_label="Study Participant 001",
            age=45,
            gender="Male",
        )
        db.add(patient)
        db.commit()
        db.refresh(patient)

        assessment = Assessment(
            patient_id=patient.id,
            created_by_user_id=user.id,
            age=45,
            gender="Male",
            total_bilirubin=1.2,
            direct_bilirubin=0.3,
            alkaline_phosphotase=180.0,
            sgpt=35.0,
            sgot=40.0,
            total_proteins=6.8,
            albumin=3.5,
            ag_ratio=1.0,
        )
        db.add(assessment)
        db.commit()
        db.refresh(assessment)

        mv = db.query(ModelVersion).filter(ModelVersion.model_key == "hybrid_ensemble").first()
        assert mv is not None

        pred = Prediction(
            assessment_id=assessment.id,
            model_version_id=mv.id,
            predicted_class=2,
            class_label="Non-Liver-Disease Class (Selector 2)",
            class_1_probability=0.3081,
            experimental_band="Low Experimental Probability Band (< 0.40)",
            response_time_ms=18.5,
        )
        report = GeneratedReport(
            report_uuid="rep-phase3-test-001",
            assessment_id=assessment.id,
            generated_by_user_id=user.id,
            title="ILPD Research Assessment Summary",
        )
        audit = AuditLog(
            user_id=user.id,
            event_type="TEST_AUDIT",
            resource="/api/v1/test",
            status_code=200,
            detail="Verified ORM foreign keys",
        )
        db.add_all([pred, report, audit])
        db.commit()

        assert len(patient.assessments) == 1
        assert len(assessment.predictions) == 1
        assert len(assessment.reports) == 1

        # Unique constraint check on patient_code
        dup = Patient(
            user_id=user.id,
            patient_code="PAT-001",
            display_label="Duplicate Code",
        )
        db.add(dup)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
