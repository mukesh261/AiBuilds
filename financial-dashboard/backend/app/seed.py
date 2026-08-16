"""Seed the database with the login, rate cards, budgets and the SYNTHETIC sample import.

Usage:
    python -m app.seed            # idempotent seed
    python -m app.seed --reset    # wipe transactional + reference data first
"""

from __future__ import annotations

import argparse
import datetime as dt
from decimal import Decimal
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app import sample_data
from app.config import get_settings
from app.db import SessionLocal
from app.models import (
    AppSetting,
    BlendedRate,
    Employee,
    EmployeeAttributeVersion,
    EmployeeRate,
    ImportBatch,
    Program,
    Project,
    TimeEntry,
    TimeEntryIssue,
    User,
)
from app.security import hash_password
from app.services import importer
from app.services.settings_service import get_app_settings
from app.services.source_adapters import get_adapter

SAMPLE_DIR = Path(__file__).resolve().parents[2] / "sample-data"
SAMPLE_FILE = SAMPLE_DIR / "clicktime-sample-synthetic.xlsx"
BROKEN_SAMPLE_FILE = SAMPLE_DIR / "clicktime-sample-with-errors.xlsx"

PROGRAMS = [
    ("Platform Modernization", "Multi-project modernization of the core platform."),
    ("Customer Experience", "Customer-facing systems and CRM work."),
]

PROJECTS = [
    # name, program, status, start, target end, approved budget
    ("Atlas Migration", "Platform Modernization", "active", dt.date(2026, 4, 1), dt.date(2026, 12, 31), 250_000),
    ("Beacon Analytics", "Platform Modernization", "active", dt.date(2026, 5, 1), dt.date(2026, 11, 30), 180_000),
    ("Corvus CRM Upgrade", "Customer Experience", "active", dt.date(2026, 3, 1), dt.date(2027, 1, 31), 300_000),
    # Intentionally under-funded so the "over budget" alert path is exercised.
    ("Delta Overrun Pilot", None, "active", dt.date(2026, 6, 1), dt.date(2026, 9, 30), 15_000),
]

EMPLOYEE_RATES = [
    ("Ana Silva", 95, dt.date(2026, 1, 1)),
    ("Ben Okafor", 85, dt.date(2026, 1, 1)),
    ("Elena Petrova", 110, dt.date(2026, 1, 1)),
    ("Elena Petrova", 120, dt.date(2026, 7, 1)),
    ("Farid Hassan", 90, dt.date(2026, 1, 1)),
    # Chen Wei and Dara Novak deliberately have no individual rate.
]

BLENDED_RATES = [
    # role_key follows the configured role dimensions: "EMP TYPE | Employment type"
    ("Contractor | Full Time", "APAC", 70, dt.date(2026, 1, 1)),
    ("Employee | Full Time", "North America", 100, dt.date(2026, 1, 1)),
    ("Employee | Full Time", "EMEA", 88, dt.date(2026, 1, 1)),
    # No "Contractor | Part Time" / LATAM entry -> Dara Novak's hours stay unrated.
]


def reset(db: Session) -> None:
    for model in (
        TimeEntryIssue,
        TimeEntry,
        ImportBatch,
        EmployeeRate,
        EmployeeAttributeVersion,
        BlendedRate,
        Employee,
        Project,
        Program,
        AppSetting,
    ):
        db.execute(delete(model))
    db.commit()


def seed_user(db: Session) -> User:
    settings = get_settings()
    email = settings.seed_admin_email.lower()
    user = db.scalars(select(User).where(User.email == email)).first()
    if user is None:
        user = User(email=email, name=settings.seed_admin_name, password_hash=hash_password(settings.seed_admin_password))
        db.add(user)
        db.flush()
    return user


def seed_programs_and_projects(db: Session) -> None:
    for name, description in PROGRAMS:
        if db.scalars(select(Program).where(Program.name == name)).first() is None:
            db.add(Program(name=name, description=description))
    db.flush()
    programs = {program.name: program for program in db.scalars(select(Program)).all()}

    for name, program_name, status, start, end, budget in PROJECTS:
        project = db.scalars(select(Project).where(Project.name == name)).first()
        if project is None:
            project = Project(name=name)
            db.add(project)
        project.program_id = programs[program_name].id if program_name else None
        project.status = status
        project.start_date = start
        project.target_end_date = end
        project.approved_budget = Decimal(budget)
    db.flush()


def seed_rates(db: Session) -> None:
    for full_name, rate, effective_from in EMPLOYEE_RATES:
        employee = importer.get_or_create_employee(db, full_name)
        existing = db.scalars(select(EmployeeRate).where(EmployeeRate.employee_id == employee.id)).all()
        if any(item.effective_from == effective_from for item in existing):
            continue
        for item in existing:
            if item.effective_to is None and item.effective_from < effective_from:
                item.effective_to = effective_from - dt.timedelta(days=1)
        db.add(
            EmployeeRate(
                employee_id=employee.id,
                cost_rate=Decimal(rate),
                effective_from=effective_from,
                source="seed",
            )
        )
    for role_key, location_key, rate, effective_from in BLENDED_RATES:
        exists = db.scalars(
            select(BlendedRate).where(
                BlendedRate.role_key == role_key,
                BlendedRate.location_key == location_key,
                BlendedRate.effective_from == effective_from,
            )
        ).first()
        if exists is None:
            db.add(
                BlendedRate(
                    role_key=role_key,
                    location_key=location_key,
                    cost_rate=Decimal(rate),
                    effective_from=effective_from,
                    source="seed",
                )
            )
    db.flush()


def seed_sample_import(db: Session, user: User, settings: AppSetting) -> ImportBatch:
    sample_data.generate_sample(SAMPLE_FILE)
    sample_data.generate_broken_sample(BROKEN_SAMPLE_FILE)
    parsed = get_adapter().parse(SAMPLE_FILE)
    return importer.run_import(
        db,
        path=SAMPLE_FILE,
        file_name=SAMPLE_FILE.name,
        mapping=parsed.suggested_mapping,
        settings=settings,
        user_id=user.id,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed the financial dashboard database.")
    parser.add_argument("--reset", action="store_true", help="delete existing data first")
    args = parser.parse_args()

    with SessionLocal() as db:
        if args.reset:
            reset(db)
        settings = get_app_settings(db)
        user = seed_user(db)
        seed_programs_and_projects(db)
        seed_rates(db)
        batch = seed_sample_import(db, user, settings)
        db.commit()

        entry_count = len(db.scalars(select(TimeEntry)).all())
        print(f"Seeded login: {get_settings().seed_admin_email} / {get_settings().seed_admin_password}")
        print(f"Sample file (synthetic): {SAMPLE_FILE}")
        print(f"Broken sample (synthetic): {BROKEN_SAMPLE_FILE}")
        print(
            f"Import #{batch.id}: {batch.rows_total} rows, {batch.rows_imported} new, "
            f"{batch.rows_updated} updated, {batch.rows_excluded_leave} leave/overhead, "
            f"{batch.rows_flagged} flagged. Total entries in DB: {entry_count}"
        )


if __name__ == "__main__":
    main()
