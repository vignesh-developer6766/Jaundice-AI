"""Add population mortality statistics table.

Revision ID: 0002_mortality_statistics
Revises: 0001_initial_schema
Create Date: 2026-12-23
"""

from alembic import op
import sqlalchemy as sa

revision = "0002_mortality_statistics"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "mortality_statistics",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("indicator_code", sa.String(length=64), nullable=False),
        sa.Column("indicator_title", sa.String(length=255), nullable=False),
        sa.Column("unit", sa.String(length=160), nullable=False),
        sa.Column("source", sa.String(length=255), nullable=False),
        sa.Column("download_date", sa.String(length=32), nullable=False),
        sa.Column("country_code", sa.String(length=16), nullable=True),
        sa.Column("country_name", sa.String(length=160), nullable=True),
        sa.Column("region", sa.String(length=160), nullable=True),
        sa.Column("spatial_type", sa.String(length=32), nullable=True),
        sa.Column("spatial_code", sa.String(length=32), nullable=True),
        sa.Column("spatial_name", sa.String(length=160), nullable=True),
        sa.Column("year", sa.Integer(), nullable=False),
        sa.Column("sex", sa.String(length=32), nullable=True),
        sa.Column("age_group", sa.String(length=64), nullable=True),
        sa.Column("value", sa.Float(), nullable=False),
        sa.Column("imported_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "indicator_code",
            "country_code",
            "year",
            "sex",
            "age_group",
            "spatial_type",
            "spatial_code",
            name="uq_mortality_observation",
        ),
    )
    op.create_index("ix_mortality_statistics_indicator_code", "mortality_statistics", ["indicator_code"], unique=False)
    op.create_index("ix_mortality_statistics_country_code", "mortality_statistics", ["country_code"], unique=False)
    op.create_index("ix_mortality_statistics_year", "mortality_statistics", ["year"], unique=False)
    op.create_index("ix_mortality_lookup", "mortality_statistics", ["indicator_code", "country_code", "year", "sex", "age_group"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_mortality_lookup", table_name="mortality_statistics")
    op.drop_index("ix_mortality_statistics_year", table_name="mortality_statistics")
    op.drop_index("ix_mortality_statistics_country_code", table_name="mortality_statistics")
    op.drop_index("ix_mortality_statistics_indicator_code", table_name="mortality_statistics")
    op.drop_table("mortality_statistics")
