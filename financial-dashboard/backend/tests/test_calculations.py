from __future__ import annotations

import datetime as dt
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models import Project, TimeEntry
from app.services import calculations
from app.services.calculations import Filters


def _costed(db: Session, employee, project, day: dt.date, hours: str, cost: str, key: str) -> None:
    db.add(
        TimeEntry(
            employee_id=employee.id,
            project_id=project.id,
            entry_date=day,
            month=day.strftime("%Y-%m"),
            hours=Decimal(hours),
            is_leave=False,
            task_name="Development",
            work_type="Project Work",
            cost_rate=Decimal(cost) / Decimal(hours),
            cost_amount=Decimal(cost),
            rate_source="employee",
            dedupe_key=key,
        )
    )


def test_project_summary_burn_remaining_and_variance(db: Session, settings, employee, project) -> None:
    _costed(db, employee, project, dt.date(2026, 1, 15), "10", "4000", "a")
    _costed(db, employee, project, dt.date(2026, 2, 15), "10", "4000", "b")
    db.commit()

    summary = calculations.project_summaries(db, Filters(), settings, as_of=dt.date(2026, 3, 1))[0]

    assert summary["actual_cost"] == Decimal("8000")
    assert summary["remaining_budget"] == Decimal("2000")
    assert summary["burn_pct"] == Decimal("80.00")
    assert summary["hours"] == Decimal("20")


def test_over_budget_project_is_flagged(db: Session, settings, employee, project) -> None:
    _costed(db, employee, project, dt.date(2026, 1, 15), "10", "12000", "c")
    db.commit()

    summary = calculations.project_summaries(db, Filters(), settings, as_of=dt.date(2026, 2, 1))[0]

    assert summary["health"] == "over_budget"
    assert summary["remaining_budget"] == Decimal("-2000")
    overview = calculations.portfolio_overview(db, Filters(), settings, as_of=dt.date(2026, 2, 1))
    assert [item["project_id"] for item in overview["needs_attention"]] == [project.id]


def test_unrated_hours_are_excluded_from_cost_but_reported(db: Session, settings, employee, project) -> None:
    _costed(db, employee, project, dt.date(2026, 1, 15), "10", "1000", "d")
    db.add(
        TimeEntry(
            employee_id=employee.id,
            project_id=project.id,
            entry_date=dt.date(2026, 1, 16),
            month="2026-01",
            hours=Decimal("5"),
            is_leave=False,
            rate_source="unrated",
            dedupe_key="e",
        )
    )
    db.commit()

    summary = calculations.project_summaries(db, Filters(), settings, as_of=dt.date(2026, 2, 1))[0]
    exceptions = calculations.unrated_exceptions(db, Filters())

    assert summary["actual_cost"] == Decimal("1000")
    assert summary["hours"] == Decimal("15")
    assert summary["unrated_hours"] == Decimal("5")
    assert exceptions[0]["hours"] == Decimal("5")


def test_leave_hours_stay_out_of_project_cost_but_count_in_utilization(
    db: Session, settings, employee, project
) -> None:
    _costed(db, employee, project, dt.date(2026, 1, 15), "10", "1000", "f")
    db.add(
        TimeEntry(
            employee_id=employee.id,
            project_id=None,
            entry_date=dt.date(2026, 1, 16),
            month="2026-01",
            hours=Decimal("10"),
            is_leave=True,
            leave_type="PTO",
            rate_source="unrated",
            dedupe_key="g",
        )
    )
    db.commit()

    summary = calculations.project_summaries(db, Filters(), settings, as_of=dt.date(2026, 2, 1))[0]
    util = calculations.utilization(db, Filters())[0]

    assert summary["hours"] == Decimal("10")
    assert util["total_hours"] == Decimal("20")
    assert util["leave_hours"] == Decimal("10")
    assert util["utilization_pct"] == Decimal("50.00")


def test_program_rollup_sums_its_projects(db: Session, settings, employee, project) -> None:
    sibling = Project(
        name="Beacon",
        program_id=project.program_id,
        status="active",
        start_date=dt.date(2026, 1, 1),
        target_end_date=dt.date(2026, 12, 31),
        approved_budget=Decimal("5000"),
    )
    db.add(sibling)
    db.flush()
    _costed(db, employee, project, dt.date(2026, 1, 15), "10", "1000", "h")
    _costed(db, employee, sibling, dt.date(2026, 1, 16), "10", "2000", "i")
    db.commit()

    rollup = calculations.program_summaries(db, Filters(), settings, as_of=dt.date(2026, 2, 1))[0]

    assert rollup["project_count"] == 2
    assert rollup["approved_budget"] == Decimal("15000")
    assert rollup["actual_cost"] == Decimal("3000")
    assert rollup["burn_pct"] == Decimal("20.00")


def test_filters_scope_the_numbers(db: Session, settings, employee, project) -> None:
    _costed(db, employee, project, dt.date(2026, 1, 15), "10", "1000", "j")
    _costed(db, employee, project, dt.date(2026, 3, 15), "10", "3000", "k")
    db.commit()

    scoped = Filters(date_from=dt.date(2026, 3, 1))
    summary = calculations.project_summaries(db, scoped, settings, as_of=dt.date(2026, 4, 1))[0]

    assert summary["actual_cost"] == Decimal("3000")


def test_breakdown_groups_by_dimension(db: Session, settings, employee, project) -> None:
    _costed(db, employee, project, dt.date(2026, 1, 15), "10", "1000", "l")
    db.commit()

    rows = calculations.breakdown(db, "task", Filters())

    assert rows[0]["label"] == "Development"
    assert rows[0]["cost"] == Decimal("1000")
