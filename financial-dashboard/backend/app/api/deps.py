from __future__ import annotations

import datetime as dt

from fastapi import Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import AppSetting
from app.services.calculations import Filters
from app.services.settings_service import get_app_settings


def app_settings(db: Session = Depends(get_db)) -> AppSetting:
    setting = get_app_settings(db)
    db.commit()
    db.refresh(setting)
    return setting


def filter_params(
    project_ids: list[int] = Query(default=[]),
    program_ids: list[int] = Query(default=[]),
    employee_ids: list[int] = Query(default=[]),
    application_service_names: list[str] = Query(default=[]),
    business_units: list[str] = Query(default=[]),
    divisions: list[str] = Query(default=[]),
    regions: list[str] = Query(default=[]),
    cost_centers: list[str] = Query(default=[]),
    teams: list[str] = Query(default=[]),
    managers: list[str] = Query(default=[]),
    work_types: list[str] = Query(default=[]),
    sub_work_types: list[str] = Query(default=[]),
    emp_types: list[str] = Query(default=[]),
    employment_types: list[str] = Query(default=[]),
    task_names: list[str] = Query(default=[]),
    date_from: dt.date | None = Query(default=None),
    date_to: dt.date | None = Query(default=None),
) -> Filters:
    return Filters(
        project_ids=project_ids,
        program_ids=program_ids,
        employee_ids=employee_ids,
        application_service_names=application_service_names,
        business_units=business_units,
        divisions=divisions,
        regions=regions,
        cost_centers=cost_centers,
        teams=teams,
        managers=managers,
        work_types=work_types,
        sub_work_types=sub_work_types,
        emp_types=emp_types,
        employment_types=employment_types,
        task_names=task_names,
        date_from=date_from,
        date_to=date_to,
    )
