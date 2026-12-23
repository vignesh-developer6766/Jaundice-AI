"""SQLAlchemy 2.0 ORM entities for Jaundice AI (Users, Patients, Assessments, Predictions, Models, Reports, Audit)."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database.session import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    """Registered platform user with RBAC role (researcher, clinician, admin)."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="researcher")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)

    patients: Mapped[list["Patient"]] = relationship(back_populates="owner_user")
    assessments: Mapped[list["Assessment"]] = relationship(back_populates="created_by_user")


class Patient(Base):
    """Pseudonymized patient profile (no real hospital identifiers required)."""

    __tablename__ = "patients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    patient_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    display_label: Mapped[str] = mapped_column(String(160), nullable=False)
    age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    gender: Mapped[str | None] = mapped_column(String(16), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)

    owner_user: Mapped["User"] = relationship(back_populates="patients")
    assessments: Mapped[list["Assessment"]] = relationship(
        back_populates="patient", cascade="all, delete-orphan"
    )


class Assessment(Base):
    """Timestamped 10-feature ILPD liver function test assessment record."""

    __tablename__ = "assessments"
    __table_args__ = (
        Index("ix_assessments_patient_date", "patient_id", "assessed_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patient_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_by_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    gender: Mapped[str] = mapped_column(String(16), nullable=False)
    total_bilirubin: Mapped[float] = mapped_column(Float, nullable=False)
    direct_bilirubin: Mapped[float] = mapped_column(Float, nullable=False)
    alkaline_phosphotase: Mapped[float] = mapped_column(Float, nullable=False)
    sgpt: Mapped[float] = mapped_column(Float, nullable=False)
    sgot: Mapped[float] = mapped_column(Float, nullable=False)
    total_proteins: Mapped[float] = mapped_column(Float, nullable=False)
    albumin: Mapped[float] = mapped_column(Float, nullable=False)
    ag_ratio: Mapped[float] = mapped_column(Float, nullable=False)
    assessed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)

    patient: Mapped["Patient"] = relationship(back_populates="assessments")
    created_by_user: Mapped["User"] = relationship(back_populates="assessments")
    predictions: Mapped[list["Prediction"]] = relationship(
        back_populates="assessment", cascade="all, delete-orphan"
    )
    reports: Mapped[list["GeneratedReport"]] = relationship(
        back_populates="assessment", cascade="all, delete-orphan"
    )


class ModelVersion(Base):
    """Registered ML model metadata, metrics JSON, and artifact path."""

    __tablename__ = "model_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    model_key: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    model_name: Mapped[str] = mapped_column(String(120), nullable=False)
    version: Mapped[str] = mapped_column(String(64), nullable=False)
    dataset_version: Mapped[str] = mapped_column(String(160), nullable=False)
    artifact_path: Mapped[str] = mapped_column(String(255), nullable=False)
    metrics_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    trained_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)

    predictions: Mapped[list["Prediction"]] = relationship(back_populates="model_version_ref")


class Prediction(Base):
    """Logged experimental prediction linked to an Assessment and ModelVersion."""

    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    assessment_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    model_version_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("model_versions.id", ondelete="SET NULL"), nullable=True
    )
    predicted_class: Mapped[int] = mapped_column(Integer, nullable=False)
    class_label: Mapped[str] = mapped_column(String(120), nullable=False)
    class_1_probability: Mapped[float] = mapped_column(Float, nullable=False)
    experimental_band: Mapped[str] = mapped_column(String(80), nullable=False)
    response_time_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    shap_summary_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)

    assessment: Mapped["Assessment"] = relationship(back_populates="predictions")
    model_version_ref: Mapped["ModelVersion | None"] = relationship(back_populates="predictions")


class GeneratedReport(Base):
    """Audit metadata for generated PDF assessment reports."""

    __tablename__ = "generated_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    report_uuid: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    assessment_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    generated_by_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)

    assessment: Mapped["Assessment"] = relationship(back_populates="reports")


class MortalityStatistic(Base):
    """Source-attributed population mortality observation imported into PostgreSQL."""

    __tablename__ = "mortality_statistics"
    __table_args__ = (
        UniqueConstraint(
            "indicator_code",
            "country_code",
            "year",
            "sex",
            "age_group",
            "spatial_type",
            "spatial_code",
            name="uq_mortality_observation",
        ),
        Index("ix_mortality_lookup", "indicator_code", "country_code", "year", "sex", "age_group"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    indicator_code: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    indicator_title: Mapped[str] = mapped_column(String(255), nullable=False)
    unit: Mapped[str] = mapped_column(String(160), nullable=False)
    source: Mapped[str] = mapped_column(String(255), nullable=False)
    download_date: Mapped[str] = mapped_column(String(32), nullable=False)
    country_code: Mapped[str | None] = mapped_column(String(16), nullable=True, index=True)
    country_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    region: Mapped[str | None] = mapped_column(String(160), nullable=True)
    spatial_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    spatial_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    spatial_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    year: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    sex: Mapped[str | None] = mapped_column(String(32), nullable=True)
    age_group: Mapped[str | None] = mapped_column(String(64), nullable=True)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    imported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)


class AuditLog(Base):
    """Security and operational audit trail (explicitly excludes raw lab values/PII)."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    event_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    resource: Mapped[str] = mapped_column(String(120), nullable=False)
    status_code: Mapped[int] = mapped_column(Integer, nullable=False, default=200)
    detail: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utc_now)
