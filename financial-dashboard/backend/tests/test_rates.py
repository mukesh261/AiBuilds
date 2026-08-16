from __future__ import annotations

import datetime as dt
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models import BlendedRate, Employee, EmployeeRate, Project, TimeEntry
from app.services import rates
from app.services.bulk_rates import close_open_rate


def _entry(db: Session, employee: Employee, project: Project, day: dt.date, hours: str = "8") -> TimeEntry:
    entry = TimeEntry(
        employee_id=employee.id,
        project_id=project.id,
        entry_date=day,
        month=day.strftime("%Y-%m"),
        hours=Decimal(hours),
        is_leave=False,
        emp_type="Employee",
        employment_type="Full Time",
        region="EMEA",
        dedupe_key=f"k-{day}-{hours}",
    )
    db.add(entry)
    db.flush()
    return entry


def test_employee_rate_wins_over_blended(
    db: Session, settings, employee, project, employee_rate, blended_rate
) -> None:
    entry = _entry(db, employee, project, dt.date(2026, 2, 1))
    rates.resolve_entry_cost(db, entry, settings)

    assert entry.rate_source == rates.RATE_SOURCE_EMPLOYEE
    assert entry.cost_rate == Decimal("100")
    assert entry.cost_amount == Decimal("800")


def test_blended_rate_is_the_fallback(db: Session, settings, employee, project, blended_rate) -> None:
    entry = _entry(db, employee, project, dt.date(2026, 2, 1))
    rates.resolve_entry_cost(db, entry, settings)

    assert entry.rate_source == rates.RATE_SOURCE_BLENDED
    assert entry.cost_amount == Decimal("400")


def test_unrated_entry_has_no_cost(db: Session, settings, employee, project) -> None:
    entry = _entry(db, employee, project, dt.date(2026, 2, 1))
    rates.resolve_entry_cost(db, entry, settings)

    assert entry.rate_source == rates.RATE_SOURCE_UNRATED
    assert entry.cost_rate is None
    assert entry.cost_amount is None


def test_effective_dated_rate_uses_rate_active_on_entry_date(
    db: Session, settings, employee, project
) -> None:
    db.add_all(
        [
            EmployeeRate(
                employee_id=employee.id,
                cost_rate=Decimal("100"),
                effective_from=dt.date(2026, 1, 1),
                effective_to=dt.date(2026, 5, 31),
                source="test",
            ),
            EmployeeRate(
                employee_id=employee.id,
                cost_rate=Decimal("130"),
                effective_from=dt.date(2026, 6, 1),
                source="test",
            ),
        ]
    )
    db.flush()

    before = _entry(db, employee, project, dt.date(2026, 3, 1))
    after = _entry(db, employee, project, dt.date(2026, 7, 1))
    rates.resolve_entry_cost(db, before, settings)
    rates.resolve_entry_cost(db, after, settings)

    assert before.cost_rate == Decimal("100")
    assert after.cost_rate == Decimal("130")


def test_leave_entries_are_never_costed(db: Session, settings, employee, employee_rate) -> None:
    entry = TimeEntry(
        employee_id=employee.id,
        project_id=None,
        entry_date=dt.date(2026, 2, 2),
        month="2026-02",
        hours=Decimal("8"),
        is_leave=True,
        leave_type="PTO",
        dedupe_key="leave-1",
    )
    db.add(entry)
    db.flush()
    rates.resolve_entry_cost(db, entry, settings)

    assert entry.cost_amount is None
    assert entry.rate_source == rates.RATE_SOURCE_UNRATED


def test_adding_a_rate_closes_the_previous_open_ended_one(db: Session, employee) -> None:
    existing = EmployeeRate(
        employee_id=employee.id,
        cost_rate=Decimal("100"),
        effective_from=dt.date(2026, 1, 1),
        source="test",
    )
    db.add(existing)
    db.flush()

    close_open_rate([existing], dt.date(2026, 6, 1))

    assert existing.effective_to == dt.date(2026, 5, 31)


def test_blended_lookup_respects_configured_dimensions(db: Session, settings, employee, project) -> None:
    db.add(
        BlendedRate(
            role_key="Employee | Full Time",
            location_key="APAC",
            cost_rate=Decimal("60"),
            effective_from=dt.date(2026, 1, 1),
            source="test",
        )
    )
    db.flush()

    entry = _entry(db, employee, project, dt.date(2026, 2, 1))
    entry.region = "APAC"
    rates.resolve_entry_cost(db, entry, settings)

    assert entry.rate_source == rates.RATE_SOURCE_BLENDED
    assert entry.cost_rate == Decimal("60")
