from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import app_settings, filter_params
from app.db import get_db
from app.models import AppSetting, Program, Project, User
from app.security import get_current_user
from app.services import calculations, exports
from app.services.calculations import Filters

router = APIRouter(prefix="/api/exports", tags=["exports"])

XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _slug(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "-", value).strip("-").lower() or "export"


def _attachment(content: bytes, filename: str, media_type: str) -> Response:
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/projects/{project_id}")
def export_project(
    project_id: int,
    fmt: str = Query(default="xlsx", pattern="^(xlsx|pdf)$"),
    db: Session = Depends(get_db),
    filters: Filters = Depends(filter_params),
    settings: AppSetting = Depends(app_settings),
    _user: User = Depends(get_current_user),
) -> Response:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    scoped = Filters(**{**filters.__dict__, "project_ids": [project_id], "program_ids": []})
    summaries = calculations.project_summaries(db, scoped, settings)
    if not summaries:
        raise HTTPException(status_code=404, detail="Project not found")
    summary = summaries[0]
    breakdowns = {
        dimension: calculations.breakdown(db, dimension, scoped)
        for dimension in ("employee", "task", "work_type")
    }
    name = _slug(project.name)
    if fmt == "pdf":
        return _attachment(exports.project_pdf(summary, breakdowns), f"project-{name}.pdf", "application/pdf")
    trend = calculations.monthly_trend(db, scoped)
    return _attachment(
        exports.project_workbook(summary, breakdowns, trend), f"project-{name}.xlsx", XLSX_MEDIA_TYPE
    )


@router.get("/programs/{program_id}")
def export_program(
    program_id: int,
    fmt: str = Query(default="xlsx", pattern="^(xlsx|pdf)$"),
    db: Session = Depends(get_db),
    filters: Filters = Depends(filter_params),
    settings: AppSetting = Depends(app_settings),
    _user: User = Depends(get_current_user),
) -> Response:
    program = db.get(Program, program_id)
    if program is None:
        raise HTTPException(status_code=404, detail="Program not found")
    scoped = Filters(**{**filters.__dict__, "program_ids": [program_id]})
    rollups = calculations.program_summaries(db, scoped, settings)
    summary = next((item for item in rollups if item["program_id"] == program_id), None)
    if summary is None:
        raise HTTPException(status_code=404, detail="Program has no projects to export")
    name = _slug(program.name)
    if fmt == "pdf":
        return _attachment(exports.program_pdf(summary), f"program-{name}.pdf", "application/pdf")
    return _attachment(exports.program_workbook(summary), f"program-{name}.xlsx", XLSX_MEDIA_TYPE)
