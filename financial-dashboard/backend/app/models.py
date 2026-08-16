from __future__ import annotations

import datetime as dt
from decimal import Decimal

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

# JSONB on Postgres; portable JSON elsewhere so the test suite can run on SQLite.
JsonColumn = JSON().with_variant(JSONB(), "postgresql")


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AppSetting(Base):
    """Single-row table holding all tunable thresholds and dimension mappings."""

    __tablename__ = "app_settings"

    id: Mapped[int] = mapped_column(primary_key=True)
    at_risk_burn_delta_pct: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    over_budget_pct: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    projection_window_weeks: Mapped[int] = mapped_column(Integer, nullable=False)
    leave_work_types: Mapped[list[str]] = mapped_column(JsonColumn, nullable=False)
    role_source_columns: Mapped[list[str]] = mapped_column(JsonColumn, nullable=False)
    location_source_column: Mapped[str] = mapped_column(String(64), nullable=False)
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Employee(Base):
    __tablename__ = "employees"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    current_manager: Mapped[str | None] = mapped_column(String(255))
    current_emp_type: Mapped[str | None] = mapped_column(String(64))
    current_employment_type: Mapped[str | None] = mapped_column(String(64))
    current_team: Mapped[str | None] = mapped_column(String(128))
    current_business_unit: Mapped[str | None] = mapped_column(String(128))
    current_cost_center: Mapped[str | None] = mapped_column(String(128))
    current_division: Mapped[str | None] = mapped_column(String(128))
    current_region: Mapped[str | None] = mapped_column(String(128))
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    attribute_versions: Mapped[list[EmployeeAttributeVersion]] = relationship(
        back_populates="employee", cascade="all, delete-orphan"
    )
    rates: Mapped[list[EmployeeRate]] = relationship(back_populates="employee", cascade="all, delete-orphan")


class EmployeeAttributeVersion(Base):
    """Effective-dated history of the attributes that repeat on every import row."""

    __tablename__ = "employee_attribute_versions"

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    effective_from: Mapped[dt.date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[dt.date | None] = mapped_column(Date)
    manager: Mapped[str | None] = mapped_column(String(255))
    emp_type: Mapped[str | None] = mapped_column(String(64))
    employment_type: Mapped[str | None] = mapped_column(String(64))
    team: Mapped[str | None] = mapped_column(String(128))
    business_unit: Mapped[str | None] = mapped_column(String(128))
    cost_center: Mapped[str | None] = mapped_column(String(128))
    division: Mapped[str | None] = mapped_column(String(128))
    region: Mapped[str | None] = mapped_column(String(128))
    bu_allocation_rollup: Mapped[str | None] = mapped_column(String(128))

    employee: Mapped[Employee] = relationship(back_populates="attribute_versions")

    __table_args__ = (Index("ix_emp_attr_employee_from", "employee_id", "effective_from"),)


class EmployeeRate(Base):
    __tablename__ = "employee_rates"

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    cost_rate: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    effective_from: Mapped[dt.date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[dt.date | None] = mapped_column(Date)
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="manual")
    notes: Mapped[str | None] = mapped_column(Text)

    employee: Mapped[Employee] = relationship(back_populates="rates")

    __table_args__ = (
        UniqueConstraint("employee_id", "effective_from", name="uq_employee_rate_from"),
        Index("ix_employee_rate_lookup", "employee_id", "effective_from"),
    )


class BlendedRate(Base):
    """Role x location fallback rate. Dimension sources are configurable."""

    __tablename__ = "blended_rates"

    id: Mapped[int] = mapped_column(primary_key=True)
    role_key: Mapped[str] = mapped_column(String(255), nullable=False)
    location_key: Mapped[str] = mapped_column(String(255), nullable=False)
    cost_rate: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    effective_from: Mapped[dt.date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[dt.date | None] = mapped_column(Date)
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="manual")
    notes: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        UniqueConstraint("role_key", "location_key", "effective_from", name="uq_blended_rate_from"),
        Index("ix_blended_rate_lookup", "role_key", "location_key", "effective_from"),
    )


class Program(Base):
    __tablename__ = "programs"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    projects: Mapped[list[Project]] = relationship(back_populates="program")


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    program_id: Mapped[int | None] = mapped_column(ForeignKey("programs.id", ondelete="SET NULL"))
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    start_date: Mapped[dt.date | None] = mapped_column(Date)
    target_end_date: Mapped[dt.date | None] = mapped_column(Date)
    approved_budget: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    program: Mapped[Program | None] = relationship(back_populates="projects")


class ImportBatch(Base):
    __tablename__ = "imports"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    source: Mapped[str] = mapped_column(String(64), nullable=False, default="clicktime_xlsx")
    file_name: Mapped[str] = mapped_column(String(512), nullable=False)
    uploaded_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    period_start: Mapped[dt.date | None] = mapped_column(Date)
    period_end: Mapped[dt.date | None] = mapped_column(Date)
    rows_total: Mapped[int] = mapped_column(Integer, default=0)
    rows_imported: Mapped[int] = mapped_column(Integer, default=0)
    rows_updated: Mapped[int] = mapped_column(Integer, default=0)
    rows_excluded_leave: Mapped[int] = mapped_column(Integer, default=0)
    rows_flagged: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="completed")
    column_mapping: Mapped[dict] = mapped_column(JsonColumn, default=dict)
    error_summary: Mapped[dict] = mapped_column(JsonColumn, default=dict)

    user: Mapped[User | None] = relationship()
    issues: Mapped[list[TimeEntryIssue]] = relationship(back_populates="import_batch", cascade="all, delete-orphan")


class TimeEntry(Base):
    __tablename__ = "time_entries"

    id: Mapped[int] = mapped_column(primary_key=True)
    import_id: Mapped[int | None] = mapped_column(ForeignKey("imports.id", ondelete="SET NULL"))
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id", ondelete="SET NULL"))

    entry_date: Mapped[dt.date] = mapped_column(Date, nullable=False)
    month: Mapped[str | None] = mapped_column(String(32))
    hours: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    fte: Mapped[Decimal | None] = mapped_column(Numeric(8, 4))
    task_name: Mapped[str | None] = mapped_column(String(255))
    application_service_name: Mapped[str | None] = mapped_column(String(255))
    work_type: Mapped[str | None] = mapped_column(String(128))
    sub_work_type: Mapped[str | None] = mapped_column(String(128))
    leave_type: Mapped[str | None] = mapped_column(String(128))
    is_leave: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # As-of snapshot of employee attributes, so historical rows keep what the
    # export said at the time even after a reorg.
    manager: Mapped[str | None] = mapped_column(String(255))
    emp_type: Mapped[str | None] = mapped_column(String(64))
    employment_type: Mapped[str | None] = mapped_column(String(64))
    team: Mapped[str | None] = mapped_column(String(128))
    business_unit: Mapped[str | None] = mapped_column(String(128))
    cost_center: Mapped[str | None] = mapped_column(String(128))
    division: Mapped[str | None] = mapped_column(String(128))
    region: Mapped[str | None] = mapped_column(String(128))
    bu_allocation_rollup: Mapped[str | None] = mapped_column(String(128))

    cost_rate: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    cost_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    rate_source: Mapped[str] = mapped_column(String(16), nullable=False, default="unrated")

    dedupe_key: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    employee: Mapped[Employee] = relationship()
    project: Mapped[Project | None] = relationship()

    __table_args__ = (
        Index("ix_time_entry_project_date", "project_id", "entry_date"),
        Index("ix_time_entry_employee_date", "employee_id", "entry_date"),
        Index("ix_time_entry_is_leave", "is_leave"),
    )


class TimeEntryIssue(Base):
    """A row that failed validation, retained for the audit trail."""

    __tablename__ = "time_entry_issues"

    id: Mapped[int] = mapped_column(primary_key=True)
    import_id: Mapped[int] = mapped_column(ForeignKey("imports.id", ondelete="CASCADE"), nullable=False)
    row_number: Mapped[int] = mapped_column(Integer, nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    raw_row: Mapped[dict] = mapped_column(JsonColumn, default=dict)

    import_batch: Mapped[ImportBatch] = relationship(back_populates="issues")
