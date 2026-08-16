"""Budget-vs-actual calculations.

Only non-leave entries with a resolved rate contribute to actual cost. Unrated
hours are reported separately so an understated total is always visible.
Thresholds come from the editable ``app_settings`` row, never from literals here.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from decimal import Decimal

from sqlalchemy import Select, and_, case, func, select
from sqlalchemy.orm import Session

from app.models import AppSetting, Employee, Program, Project, TimeEntry
from app.services.rates import RATE_SOURCE_BLENDED, RATE_SOURCE_UNRATED

ZERO = Decimal("0.00")

STATUS_ON_TRACK = "on_track"
STATUS_AT_RISK = "at_risk"
STATUS_OVER_BUDGET = "over_budget"
STATUS_NO_BUDGET = "no_budget"


@dataclass
class Filters:
    project_ids: list[int] = field(default_factory=list)
    program_ids: list[int] = field(default_factory=list)
    employee_ids: list[int] = field(default_factory=list)
    application_service_names: list[str] = field(default_factory=list)
    business_units: list[str] = field(default_factory=list)
    divisions: list[str] = field(default_factory=list)
    regions: list[str] = field(default_factory=list)
    cost_centers: list[str] = field(default_factory=list)
    teams: list[str] = field(default_factory=list)
    managers: list[str] = field(default_factory=list)
    work_types: list[str] = field(default_factory=list)
    sub_work_types: list[str] = field(default_factory=list)
    emp_types: list[str] = field(default_factory=list)
    employment_types: list[str] = field(default_factory=list)
    task_names: list[str] = field(default_factory=list)
    date_from: dt.date | None = None
    date_to: dt.date | None = None


_COLUMN_FILTERS = {
    "project_ids": TimeEntry.project_id,
    "employee_ids": TimeEntry.employee_id,
    "application_service_names": TimeEntry.application_service_name,
    "business_units": TimeEntry.business_unit,
    "divisions": TimeEntry.division,
    "regions": TimeEntry.region,
    "cost_centers": TimeEntry.cost_center,
    "teams": TimeEntry.team,
    "managers": TimeEntry.manager,
    "work_types": TimeEntry.work_type,
    "sub_work_types": TimeEntry.sub_work_type,
    "emp_types": TimeEntry.emp_type,
    "employment_types": TimeEntry.employment_type,
    "task_names": TimeEntry.task_name,
}


def apply_filters(stmt: Select, filters: Filters, *, include_leave: bool) -> Select:
    for attribute, column in _COLUMN_FILTERS.items():
        values = getattr(filters, attribute)
        if values:
            stmt = stmt.where(column.in_(values))
    if filters.program_ids:
        stmt = stmt.where(
            TimeEntry.project_id.in_(select(Project.id).where(Project.program_id.in_(filters.program_ids)))
        )
    if filters.date_from:
        stmt = stmt.where(TimeEntry.entry_date >= filters.date_from)
    if filters.date_to:
        stmt = stmt.where(TimeEntry.entry_date <= filters.date_to)
    if not include_leave:
        stmt = stmt.where(TimeEntry.is_leave.is_(False))
    return stmt


def _totals_expressions():
    costed = and_(TimeEntry.is_leave.is_(False), TimeEntry.rate_source != RATE_SOURCE_UNRATED)
    return {
        "hours": func.coalesce(func.sum(TimeEntry.hours), 0),
        "cost": func.coalesce(func.sum(func.coalesce(TimeEntry.cost_amount, 0)), 0),
        "costed_hours": func.coalesce(func.sum(case((costed, TimeEntry.hours), else_=0)), 0),
        "unrated_hours": func.coalesce(
            func.sum(
                case(
                    (and_(TimeEntry.is_leave.is_(False), TimeEntry.rate_source == RATE_SOURCE_UNRATED), TimeEntry.hours),
                    else_=0,
                )
            ),
            0,
        ),
        "blended_hours": func.coalesce(
            func.sum(case((TimeEntry.rate_source == RATE_SOURCE_BLENDED, TimeEntry.hours), else_=0)), 0
        ),
        "blended_cost": func.coalesce(
            func.sum(
                case((TimeEntry.rate_source == RATE_SOURCE_BLENDED, func.coalesce(TimeEntry.cost_amount, 0)), else_=0)
            ),
            0,
        ),
        "entry_count": func.count(TimeEntry.id),
    }


def _dec(value) -> Decimal:
    return Decimal(str(value or 0)).quantize(Decimal("0.01"))


def elapsed_pct(project: Project, as_of: dt.date) -> Decimal | None:
    if not project.start_date or not project.target_end_date:
        return None
    total_days = (project.target_end_date - project.start_date).days
    if total_days <= 0:
        return Decimal("100.00")
    elapsed = (min(as_of, project.target_end_date) - project.start_date).days
    elapsed = max(elapsed, 0)
    return (Decimal(elapsed) / Decimal(total_days) * 100).quantize(Decimal("0.01"))


def project_status(
    *,
    budget: Decimal | None,
    burn_pct: Decimal | None,
    projected_cost: Decimal | None,
    elapsed: Decimal | None,
    settings: AppSetting,
) -> str:
    if not budget or budget <= 0 or burn_pct is None:
        return STATUS_NO_BUDGET
    if burn_pct >= Decimal(settings.over_budget_pct):
        return STATUS_OVER_BUDGET
    if projected_cost is not None and projected_cost > budget:
        return STATUS_AT_RISK
    if elapsed is not None and burn_pct > elapsed + Decimal(settings.at_risk_burn_delta_pct):
        return STATUS_AT_RISK
    return STATUS_ON_TRACK


def _project_totals(db: Session, filters: Filters) -> dict[int, dict]:
    expressions = _totals_expressions()
    stmt = select(
        TimeEntry.project_id,
        expressions["hours"].label("hours"),
        expressions["cost"].label("cost"),
        expressions["unrated_hours"].label("unrated_hours"),
        expressions["blended_hours"].label("blended_hours"),
        expressions["blended_cost"].label("blended_cost"),
        expressions["entry_count"].label("entry_count"),
        func.min(TimeEntry.entry_date).label("first_entry"),
        func.max(TimeEntry.entry_date).label("last_entry"),
    ).group_by(TimeEntry.project_id)
    stmt = apply_filters(stmt, filters, include_leave=False)
    return {row.project_id: dict(row._mapping) for row in db.execute(stmt) if row.project_id is not None}


def _recent_spend(db: Session, filters: Filters, window_weeks: int, as_of: dt.date) -> dict[int, Decimal]:
    window_start = as_of - dt.timedelta(weeks=window_weeks)
    stmt = (
        select(TimeEntry.project_id, func.coalesce(func.sum(func.coalesce(TimeEntry.cost_amount, 0)), 0).label("cost"))
        .where(TimeEntry.entry_date >= window_start)
        .group_by(TimeEntry.project_id)
    )
    stmt = apply_filters(stmt, filters, include_leave=False)
    return {row.project_id: _dec(row.cost) for row in db.execute(stmt) if row.project_id is not None}


def project_summaries(
    db: Session, filters: Filters, settings: AppSetting, as_of: dt.date | None = None
) -> list[dict]:
    as_of = as_of or dt.date.today()
    totals = _project_totals(db, filters)
    recent = _recent_spend(db, filters, settings.projection_window_weeks, as_of)

    project_stmt = select(Project).order_by(Project.name)
    if filters.project_ids:
        project_stmt = project_stmt.where(Project.id.in_(filters.project_ids))
    if filters.program_ids:
        project_stmt = project_stmt.where(Project.program_id.in_(filters.program_ids))
    projects = db.scalars(project_stmt).all()

    summaries: list[dict] = []
    for project in projects:
        row = totals.get(project.id, {})
        actual_cost = _dec(row.get("cost"))
        budget = _dec(project.approved_budget) if project.approved_budget is not None else None
        burn_pct = (actual_cost / budget * 100).quantize(Decimal("0.01")) if budget and budget > 0 else None
        remaining = (budget - actual_cost) if budget is not None else None
        elapsed = elapsed_pct(project, as_of)

        projected = _project_at_completion(
            actual_cost=actual_cost,
            recent_cost=recent.get(project.id, ZERO),
            window_weeks=settings.projection_window_weeks,
            as_of=as_of,
            target_end_date=project.target_end_date,
        )
        variance = (projected - budget) if (projected is not None and budget is not None) else None
        variance_pct = (
            (variance / budget * 100).quantize(Decimal("0.01"))
            if (variance is not None and budget and budget > 0)
            else None
        )

        summaries.append(
            {
                "project_id": project.id,
                "project_name": project.name,
                "program_id": project.program_id,
                "program_name": project.program.name if project.program else None,
                "status": project.status,
                "start_date": project.start_date,
                "target_end_date": project.target_end_date,
                "approved_budget": budget,
                "actual_cost": actual_cost,
                "hours": _dec(row.get("hours")),
                "unrated_hours": _dec(row.get("unrated_hours")),
                "blended_hours": _dec(row.get("blended_hours")),
                "blended_cost": _dec(row.get("blended_cost")),
                "entry_count": int(row.get("entry_count") or 0),
                "first_entry_date": row.get("first_entry"),
                "last_entry_date": row.get("last_entry"),
                "burn_pct": burn_pct,
                "remaining_budget": remaining,
                "elapsed_pct": elapsed,
                "projected_cost_at_completion": projected,
                "variance_amount": variance,
                "variance_pct": variance_pct,
                "health": project_status(
                    budget=budget, burn_pct=burn_pct, projected_cost=projected, elapsed=elapsed, settings=settings
                ),
            }
        )
    return summaries


def _project_at_completion(
    *,
    actual_cost: Decimal,
    recent_cost: Decimal,
    window_weeks: int,
    as_of: dt.date,
    target_end_date: dt.date | None,
) -> Decimal | None:
    """Simple run-rate extrapolation of recent spend to the target end date."""
    if target_end_date is None:
        return None
    if target_end_date <= as_of:
        return actual_cost
    weekly_rate = recent_cost / Decimal(window_weeks) if window_weeks else ZERO
    weeks_remaining = Decimal((target_end_date - as_of).days) / Decimal(7)
    return (actual_cost + weekly_rate * weeks_remaining).quantize(Decimal("0.01"))


def program_summaries(db: Session, filters: Filters, settings: AppSetting, as_of: dt.date | None = None) -> list[dict]:
    as_of = as_of or dt.date.today()
    projects = project_summaries(db, filters, settings, as_of)
    programs = {program.id: program for program in db.scalars(select(Program).order_by(Program.name)).all()}

    grouped: dict[int | None, list[dict]] = {}
    for summary in projects:
        grouped.setdefault(summary["program_id"], []).append(summary)

    rollups: list[dict] = []
    for program_id, members in grouped.items():
        if program_id is None:
            continue
        program = programs.get(program_id)
        if program is None:
            continue
        budget = sum((m["approved_budget"] or ZERO for m in members), ZERO)
        actual = sum((m["actual_cost"] for m in members), ZERO)
        burn_pct = (actual / budget * 100).quantize(Decimal("0.01")) if budget > 0 else None
        projected = sum(
            (m["projected_cost_at_completion"] or m["actual_cost"] for m in members),
            ZERO,
        )
        elapsed_values = [m["elapsed_pct"] for m in members if m["elapsed_pct"] is not None]
        elapsed = (sum(elapsed_values) / len(elapsed_values)).quantize(Decimal("0.01")) if elapsed_values else None
        variance = projected - budget if budget > 0 else None
        rollups.append(
            {
                "program_id": program.id,
                "program_name": program.name,
                "description": program.description,
                "project_count": len(members),
                "approved_budget": budget,
                "actual_cost": actual,
                "hours": sum((m["hours"] for m in members), ZERO),
                "unrated_hours": sum((m["unrated_hours"] for m in members), ZERO),
                "burn_pct": burn_pct,
                "remaining_budget": budget - actual if budget > 0 else None,
                "elapsed_pct": elapsed,
                "projected_cost_at_completion": projected,
                "variance_amount": variance,
                "variance_pct": (variance / budget * 100).quantize(Decimal("0.01")) if variance is not None and budget > 0 else None,
                "health": project_status(
                    budget=budget if budget > 0 else None,
                    burn_pct=burn_pct,
                    projected_cost=projected,
                    elapsed=elapsed,
                    settings=settings,
                ),
                "projects": members,
            }
        )
    rollups.sort(key=lambda item: item["program_name"])
    return rollups


BREAKDOWN_DIMENSIONS = {
    "employee": TimeEntry.employee_id,
    "task": TimeEntry.task_name,
    "work_type": TimeEntry.work_type,
    "sub_work_type": TimeEntry.sub_work_type,
    "application_service_name": TimeEntry.application_service_name,
    "team": TimeEntry.team,
    "project": TimeEntry.project_id,
}


def breakdown(
    db: Session, dimension: str, filters: Filters, *, include_leave: bool = False
) -> list[dict]:
    if dimension not in BREAKDOWN_DIMENSIONS:
        raise ValueError(f"Unsupported breakdown dimension '{dimension}'")
    column = BREAKDOWN_DIMENSIONS[dimension]
    expressions = _totals_expressions()
    stmt = select(
        column.label("key"),
        expressions["hours"].label("hours"),
        expressions["cost"].label("cost"),
        expressions["unrated_hours"].label("unrated_hours"),
        expressions["blended_hours"].label("blended_hours"),
        expressions["entry_count"].label("entry_count"),
    ).group_by(column)
    stmt = apply_filters(stmt, filters, include_leave=include_leave)
    rows = db.execute(stmt).all()

    labels: dict = {}
    if dimension == "employee":
        labels = {
            employee.id: employee.full_name
            for employee in db.scalars(select(Employee).where(Employee.id.in_([r.key for r in rows if r.key]))).all()
        }
    elif dimension == "project":
        labels = {
            project.id: project.name
            for project in db.scalars(select(Project).where(Project.id.in_([r.key for r in rows if r.key]))).all()
        }

    results = [
        {
            "dimension": dimension,
            "key": row.key,
            "label": labels.get(row.key, row.key if row.key is not None else "(none)"),
            "hours": _dec(row.hours),
            "cost": _dec(row.cost),
            "unrated_hours": _dec(row.unrated_hours),
            "blended_hours": _dec(row.blended_hours),
            "entry_count": int(row.entry_count),
        }
        for row in rows
    ]
    results.sort(key=lambda item: item["cost"], reverse=True)
    return results


def monthly_trend(db: Session, filters: Filters) -> list[dict]:
    month = func.to_char(TimeEntry.entry_date, "YYYY-MM").label("month")
    stmt = (
        select(
            month,
            func.coalesce(func.sum(TimeEntry.hours), 0).label("hours"),
            func.coalesce(func.sum(func.coalesce(TimeEntry.cost_amount, 0)), 0).label("cost"),
        )
        .group_by(month)
        .order_by(month)
    )
    stmt = apply_filters(stmt, filters, include_leave=False)
    running = ZERO
    series: list[dict] = []
    for row in db.execute(stmt):
        cost = _dec(row.cost)
        running += cost
        series.append(
            {"month": row.month, "hours": _dec(row.hours), "cost": cost, "cumulative_cost": running}
        )
    return series


def utilization(db: Session, filters: Filters) -> list[dict]:
    """Hours, FTE and cost by employee, split into project vs non-project work."""
    expressions = _totals_expressions()
    project_hours = func.coalesce(
        func.sum(case((TimeEntry.is_leave.is_(False), TimeEntry.hours), else_=0)), 0
    )
    leave_hours = func.coalesce(func.sum(case((TimeEntry.is_leave.is_(True), TimeEntry.hours), else_=0)), 0)
    stmt = (
        select(
            TimeEntry.employee_id.label("employee_id"),
            Employee.full_name.label("full_name"),
            expressions["hours"].label("total_hours"),
            project_hours.label("project_hours"),
            leave_hours.label("leave_hours"),
            expressions["cost"].label("cost"),
            expressions["unrated_hours"].label("unrated_hours"),
            expressions["blended_hours"].label("blended_hours"),
            func.coalesce(func.avg(TimeEntry.fte), 0).label("avg_fte"),
            func.count(func.distinct(TimeEntry.project_id)).label("project_count"),
        )
        .join(Employee, Employee.id == TimeEntry.employee_id)
        .group_by(TimeEntry.employee_id, Employee.full_name)
    )
    stmt = apply_filters(stmt, filters, include_leave=True)
    rows = db.execute(stmt).all()
    results = [
        {
            "employee_id": row.employee_id,
            "full_name": row.full_name,
            "total_hours": _dec(row.total_hours),
            "project_hours": _dec(row.project_hours),
            "leave_hours": _dec(row.leave_hours),
            "cost": _dec(row.cost),
            "unrated_hours": _dec(row.unrated_hours),
            "blended_hours": _dec(row.blended_hours),
            "avg_fte": Decimal(str(row.avg_fte or 0)).quantize(Decimal("0.0001")),
            "project_count": int(row.project_count),
            "utilization_pct": (
                (_dec(row.project_hours) / _dec(row.total_hours) * 100).quantize(Decimal("0.01"))
                if _dec(row.total_hours) > 0
                else ZERO
            ),
        }
        for row in rows
    ]
    results.sort(key=lambda item: item["total_hours"], reverse=True)
    return results


def unrated_exceptions(db: Session, filters: Filters) -> list[dict]:
    stmt = (
        select(
            TimeEntry.employee_id,
            Employee.full_name,
            TimeEntry.project_id,
            Project.name.label("project_name"),
            func.sum(TimeEntry.hours).label("hours"),
            func.count(TimeEntry.id).label("entry_count"),
        )
        .join(Employee, Employee.id == TimeEntry.employee_id)
        .outerjoin(Project, Project.id == TimeEntry.project_id)
        .where(TimeEntry.rate_source == RATE_SOURCE_UNRATED)
        .group_by(TimeEntry.employee_id, Employee.full_name, TimeEntry.project_id, Project.name)
    )
    stmt = apply_filters(stmt, filters, include_leave=False)
    rows = db.execute(stmt).all()
    results = [
        {
            "employee_id": row.employee_id,
            "full_name": row.full_name,
            "project_id": row.project_id,
            "project_name": row.project_name,
            "hours": _dec(row.hours),
            "entry_count": int(row.entry_count),
        }
        for row in rows
    ]
    results.sort(key=lambda item: item["hours"], reverse=True)
    return results


def portfolio_overview(db: Session, filters: Filters, settings: AppSetting, as_of: dt.date | None = None) -> dict:
    as_of = as_of or dt.date.today()
    projects = project_summaries(db, filters, settings, as_of)
    needs_attention = [
        summary for summary in projects if summary["health"] in {STATUS_AT_RISK, STATUS_OVER_BUDGET}
    ]
    needs_attention.sort(key=lambda item: item["burn_pct"] or ZERO, reverse=True)
    unrated = unrated_exceptions(db, filters)
    return {
        "as_of": as_of,
        "project_count": len(projects),
        "total_budget": sum((p["approved_budget"] or ZERO for p in projects), ZERO),
        "total_actual_cost": sum((p["actual_cost"] for p in projects), ZERO),
        "total_hours": sum((p["hours"] for p in projects), ZERO),
        "unrated_hours": sum((item["hours"] for item in unrated), ZERO),
        "unrated_entry_count": sum(item["entry_count"] for item in unrated),
        "projects_without_budget": [p["project_name"] for p in projects if not p["approved_budget"]],
        "needs_attention": needs_attention,
        "status_counts": {
            status: len([p for p in projects if p["health"] == status])
            for status in (STATUS_ON_TRACK, STATUS_AT_RISK, STATUS_OVER_BUDGET, STATUS_NO_BUDGET)
        },
    }
