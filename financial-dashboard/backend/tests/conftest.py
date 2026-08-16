from __future__ import annotations

import datetime as dt
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.models import Base, BlendedRate, Employee, EmployeeRate, Program, Project
from app.services.settings_service import get_app_settings


@pytest.fixture()
def db() -> Session:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def settings(db: Session):
    setting = get_app_settings(db)
    db.commit()
    return setting


@pytest.fixture()
def project(db: Session) -> Project:
    program = Program(name="Platform")
    db.add(program)
    db.flush()
    item = Project(
        name="Atlas",
        program_id=program.id,
        status="active",
        start_date=dt.date(2026, 1, 1),
        target_end_date=dt.date(2026, 12, 31),
        approved_budget=Decimal("10000"),
    )
    db.add(item)
    db.commit()
    return item


@pytest.fixture()
def employee(db: Session) -> Employee:
    person = Employee(
        full_name="Ana Silva",
        current_emp_type="Employee",
        current_employment_type="Full Time",
        current_region="EMEA",
    )
    db.add(person)
    db.commit()
    return person


@pytest.fixture()
def sample_xlsx(tmp_path: Path) -> Path:
    from openpyxl import Workbook

    from app.services.source_adapters import CANONICAL_FIELDS, FIELD_LABELS

    workbook = Workbook()
    sheet = workbook.active
    headers = [FIELD_LABELS[field] for field in CANONICAL_FIELDS]
    sheet.append(headers)

    def row(**values: object) -> list[object]:
        return [values.get(field) for field in CANONICAL_FIELDS]

    sheet.append(
        row(
            month="2026-01",
            entry_date=dt.date(2026, 1, 5),
            full_name="Ana Silva",
            project_name="Atlas",
            hours=8,
            fte=1,
            task_name="Development",
            work_type="Project Work",
            emp_type="Employee",
            employment_type="Full Time",
            region="EMEA",
        )
    )
    sheet.append(
        row(
            month="2026-01",
            entry_date=dt.date(2026, 1, 6),
            full_name="Ana Silva",
            hours=8,
            leave_type="PTO",
            work_type="Leave",
            task_name="Leave",
            emp_type="Employee",
            employment_type="Full Time",
            region="EMEA",
        )
    )
    sheet.append(
        row(
            month="2026-01",
            entry_date=dt.date(2026, 1, 7),
            full_name="Ana Silva",
            hours=0,
            project_name="Atlas",
            work_type="Project Work",
        )
    )
    sheet.append(
        row(
            month="2026-01",
            entry_date=dt.date(2026, 1, 8),
            full_name="Ana Silva",
            hours=4,
            work_type="Project Work",
        )
    )
    path = tmp_path / "sample.xlsx"
    workbook.save(path)
    return path


@pytest.fixture()
def employee_rate(db: Session, employee: Employee) -> EmployeeRate:
    rate = EmployeeRate(
        employee_id=employee.id,
        cost_rate=Decimal("100"),
        effective_from=dt.date(2026, 1, 1),
        source="test",
    )
    db.add(rate)
    db.commit()
    return rate


@pytest.fixture()
def blended_rate(db: Session) -> BlendedRate:
    rate = BlendedRate(
        role_key="Employee | Full Time",
        location_key="EMEA",
        cost_rate=Decimal("50"),
        effective_from=dt.date(2026, 1, 1),
        source="test",
    )
    db.add(rate)
    db.commit()
    return rate
