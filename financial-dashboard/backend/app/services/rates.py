"""Rate resolution: employee-specific rate -> blended role/location rate -> unrated.

An entry is never silently costed at $0: when neither rate exists the entry is
marked ``unrated``, kept out of actual-cost totals, and reported as an exception.
"""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.models import AppSetting, BlendedRate, EmployeeRate, TimeEntry

RATE_SOURCE_EMPLOYEE = "employee"
RATE_SOURCE_BLENDED = "blended"
RATE_SOURCE_UNRATED = "unrated"

BLENDED_KEY_SEPARATOR = " | "


def build_role_key(attributes: dict[str, str | None], settings: AppSetting) -> str:
    parts = [(attributes.get(column) or "").strip() for column in settings.role_source_columns]
    return BLENDED_KEY_SEPARATOR.join(part for part in parts if part)


def build_location_key(attributes: dict[str, str | None], settings: AppSetting) -> str:
    return (attributes.get(settings.location_source_column) or "").strip()


def entry_attributes(entry: TimeEntry) -> dict[str, str | None]:
    return {
        "emp_type": entry.emp_type,
        "employment_type": entry.employment_type,
        "team": entry.team,
        "business_unit": entry.business_unit,
        "division": entry.division,
        "cost_center": entry.cost_center,
        "region": entry.region,
    }


def _effective_on(effective_from, effective_to, on_date: dt.date):
    return and_(
        effective_from <= on_date,
        or_(effective_to.is_(None), effective_to >= on_date),
    )


def find_employee_rate(db: Session, employee_id: int, on_date: dt.date) -> EmployeeRate | None:
    stmt = (
        select(EmployeeRate)
        .where(
            EmployeeRate.employee_id == employee_id,
            _effective_on(EmployeeRate.effective_from, EmployeeRate.effective_to, on_date),
        )
        .order_by(EmployeeRate.effective_from.desc())
        .limit(1)
    )
    return db.scalars(stmt).first()


def find_blended_rate(db: Session, role_key: str, location_key: str, on_date: dt.date) -> BlendedRate | None:
    if not role_key or not location_key:
        return None
    stmt = (
        select(BlendedRate)
        .where(
            BlendedRate.role_key == role_key,
            BlendedRate.location_key == location_key,
            _effective_on(BlendedRate.effective_from, BlendedRate.effective_to, on_date),
        )
        .order_by(BlendedRate.effective_from.desc())
        .limit(1)
    )
    return db.scalars(stmt).first()


def resolve_entry_cost(db: Session, entry: TimeEntry, settings: AppSetting) -> None:
    """Set ``cost_rate``, ``cost_amount`` and ``rate_source`` on a time entry."""
    if entry.is_leave:
        # Leave/overhead rows are retained for utilization but carry no project cost.
        entry.cost_rate = None
        entry.cost_amount = None
        entry.rate_source = RATE_SOURCE_UNRATED
        return

    employee_rate = find_employee_rate(db, entry.employee_id, entry.entry_date)
    if employee_rate is not None:
        entry.cost_rate = employee_rate.cost_rate
        entry.cost_amount = (Decimal(entry.hours) * employee_rate.cost_rate).quantize(Decimal("0.01"))
        entry.rate_source = RATE_SOURCE_EMPLOYEE
        return

    attributes = entry_attributes(entry)
    blended = find_blended_rate(
        db,
        build_role_key(attributes, settings),
        build_location_key(attributes, settings),
        entry.entry_date,
    )
    if blended is not None:
        entry.cost_rate = blended.cost_rate
        entry.cost_amount = (Decimal(entry.hours) * blended.cost_rate).quantize(Decimal("0.01"))
        entry.rate_source = RATE_SOURCE_BLENDED
        return

    entry.cost_rate = None
    entry.cost_amount = None
    entry.rate_source = RATE_SOURCE_UNRATED


def recost_all_entries(db: Session, settings: AppSetting) -> int:
    """Recompute costs for every entry. Run after any rate or settings change."""
    entries = db.scalars(select(TimeEntry)).all()
    for entry in entries:
        resolve_entry_cost(db, entry, settings)
    db.flush()
    return len(entries)
