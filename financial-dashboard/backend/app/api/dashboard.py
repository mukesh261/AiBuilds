from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import app_settings, filter_params
from app.db import get_db
from app.models import AppSetting, Employee, Program, Project, TimeEntry, User
from app.schemas import TimeEntryOut, TimeEntryPage, TimeEntryRow
from app.security import get_current_user
from app.services import calculations
from app.services.calculations import Filters

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/overview")
def overview(
    db: Session = Depends(get_db),
    filters: Filters = Depends(filter_params),
    settings: AppSetting = Depends(app_settings),
    _user: User = Depends(get_current_user),
) -> dict:
    return calculations.portfolio_overview(db, filters, settings)


@router.get("/projects")
def projects(
    db: Session = Depends(get_db),
    filters: Filters = Depends(filter_params),
    settings: AppSetting = Depends(app_settings),
    _user: User = Depends(get_current_user),
) -> list[dict]:
    return calculations.project_summaries(db, filters, settings)


@router.get("/projects/{project_id}")
def project_detail(
    project_id: int,
    db: Session = Depends(get_db),
    filters: Filters = Depends(filter_params),
    settings: AppSetting = Depends(app_settings),
    _user: User = Depends(get_current_user),
) -> dict:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    scoped = Filters(**{**filters.__dict__, "project_ids": [project_id], "program_ids": []})
    summaries = calculations.project_summaries(db, scoped, settings)
    if not summaries:
        raise HTTPException(status_code=404, detail="Project not found")
    return {
        "summary": summaries[0],
        "trend": calculations.monthly_trend(db, scoped),
        "breakdowns": {
            dimension: calculations.breakdown(db, dimension, scoped)
            for dimension in (
                "employee",
                "task",
                "work_type",
                "sub_work_type",
                "application_service_name",
                "team",
            )
        },
        "unrated": calculations.unrated_exceptions(db, scoped),
    }


@router.get("/programs")
def programs(
    db: Session = Depends(get_db),
    filters: Filters = Depends(filter_params),
    settings: AppSetting = Depends(app_settings),
    _user: User = Depends(get_current_user),
) -> list[dict]:
    return calculations.program_summaries(db, filters, settings)


@router.get("/programs/{program_id}")
def program_detail(
    program_id: int,
    db: Session = Depends(get_db),
    filters: Filters = Depends(filter_params),
    settings: AppSetting = Depends(app_settings),
    _user: User = Depends(get_current_user),
) -> dict:
    program = db.get(Program, program_id)
    if program is None:
        raise HTTPException(status_code=404, detail="Program not found")
    scoped = Filters(**{**filters.__dict__, "program_ids": [program_id]})
    rollups = calculations.program_summaries(db, scoped, settings)
    summary = next((item for item in rollups if item["program_id"] == program_id), None)
    if summary is None:
        summary = {
            "program_id": program.id,
            "program_name": program.name,
            "description": program.description,
            "project_count": 0,
            "projects": [],
        }
    return {"summary": summary, "trend": calculations.monthly_trend(db, scoped)}


@router.get("/breakdown")
def breakdown(
    dimension: str = Query(...),
    include_leave: bool = Query(default=False),
    db: Session = Depends(get_db),
    filters: Filters = Depends(filter_params),
    _user: User = Depends(get_current_user),
) -> list[dict]:
    try:
        return calculations.breakdown(db, dimension, filters, include_leave=include_leave)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/trend")
def trend(
    db: Session = Depends(get_db),
    filters: Filters = Depends(filter_params),
    _user: User = Depends(get_current_user),
) -> list[dict]:
    return calculations.monthly_trend(db, filters)


@router.get("/utilization")
def utilization(
    db: Session = Depends(get_db),
    filters: Filters = Depends(filter_params),
    _user: User = Depends(get_current_user),
) -> list[dict]:
    return calculations.utilization(db, filters)


@router.get("/unrated")
def unrated(
    db: Session = Depends(get_db),
    filters: Filters = Depends(filter_params),
    _user: User = Depends(get_current_user),
) -> list[dict]:
    return calculations.unrated_exceptions(db, filters)


@router.get("/time-entries", response_model=TimeEntryPage)
def time_entries(
    include_leave: bool = Query(default=True),
    limit: int = Query(default=100, le=1000),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    filters: Filters = Depends(filter_params),
    _user: User = Depends(get_current_user),
) -> TimeEntryPage:
    count_stmt = calculations.apply_filters(
        select(func.count(TimeEntry.id)), filters, include_leave=include_leave
    )
    total = db.scalar(count_stmt) or 0

    stmt = (
        select(TimeEntry, Employee.full_name, Project.name, Project.program_id, Program.name)
        .join(Employee, Employee.id == TimeEntry.employee_id)
        .outerjoin(Project, Project.id == TimeEntry.project_id)
        .outerjoin(Program, Program.id == Project.program_id)
        .order_by(TimeEntry.entry_date.desc(), TimeEntry.id.desc())
        .limit(limit)
        .offset(offset)
    )
    stmt = calculations.apply_filters(stmt, filters, include_leave=include_leave)

    items: list[TimeEntryRow] = []
    for entry, employee_name, project_name, program_id, program_name in db.execute(stmt):
        base = TimeEntryOut.model_validate(entry).model_dump()
        items.append(
            TimeEntryRow(
                **base,
                employee_name=employee_name,
                project_name=project_name,
                program_id=program_id,
                program_name=program_name,
            )
        )
    return TimeEntryPage(total=total, limit=limit, offset=offset, items=items)


@router.get("/time-entries/{entry_id}/rollup")
def entry_rollup(
    entry_id: int,
    db: Session = Depends(get_db),
    settings: AppSetting = Depends(app_settings),
    _user: User = Depends(get_current_user),
) -> dict:
    """Bottom-up drill: entry -> project -> program, with the sibling context."""
    entry = db.get(TimeEntry, entry_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="Time entry not found")
    project = db.get(Project, entry.project_id) if entry.project_id else None
    program = db.get(Program, project.program_id) if project and project.program_id else None
    employee = db.get(Employee, entry.employee_id)
    project_summary = None
    if project is not None:
        summaries = calculations.project_summaries(db, Filters(project_ids=[project.id]), settings)
        project_summary = summaries[0] if summaries else None
    return {
        "entry": {
            "id": entry.id,
            "entry_date": entry.entry_date,
            "hours": entry.hours,
            "cost_amount": entry.cost_amount,
            "cost_rate": entry.cost_rate,
            "rate_source": entry.rate_source,
            "task_name": entry.task_name,
            "work_type": entry.work_type,
            "sub_work_type": entry.sub_work_type,
            "is_leave": entry.is_leave,
            "application_service_name": entry.application_service_name,
        },
        "employee": {"id": employee.id, "full_name": employee.full_name} if employee else None,
        "project": project_summary,
        "program": {"id": program.id, "name": program.name} if program else None,
    }


@router.get("/filter-options")
def filter_options(db: Session = Depends(get_db), _user: User = Depends(get_current_user)) -> dict:
    def distinct(column) -> list[str]:
        values = db.scalars(select(column).where(column.is_not(None)).distinct().order_by(column)).all()
        return [value for value in values if value]

    return {
        "projects": [
            {"id": project.id, "name": project.name, "program_id": project.program_id}
            for project in db.scalars(select(Project).order_by(Project.name)).all()
        ],
        "programs": [
            {"id": program.id, "name": program.name}
            for program in db.scalars(select(Program).order_by(Program.name)).all()
        ],
        "employees": [
            {"id": employee.id, "name": employee.full_name}
            for employee in db.scalars(select(Employee).order_by(Employee.full_name)).all()
        ],
        "application_service_names": distinct(TimeEntry.application_service_name),
        "business_units": distinct(TimeEntry.business_unit),
        "divisions": distinct(TimeEntry.division),
        "regions": distinct(TimeEntry.region),
        "cost_centers": distinct(TimeEntry.cost_center),
        "teams": distinct(TimeEntry.team),
        "managers": distinct(TimeEntry.manager),
        "work_types": distinct(TimeEntry.work_type),
        "sub_work_types": distinct(TimeEntry.sub_work_type),
        "emp_types": distinct(TimeEntry.emp_type),
        "employment_types": distinct(TimeEntry.employment_type),
        "task_names": distinct(TimeEntry.task_name),
    }
