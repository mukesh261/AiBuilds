from __future__ import annotations

import json
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import app_settings
from app.config import get_settings
from app.db import get_db
from app.models import AppSetting, ImportBatch, User
from app.schemas import (
    ImportCommitRequest,
    ImportDetailOut,
    ImportOut,
    ImportPreviewOut,
)
from app.security import get_current_user
from app.services import importer
from app.services.source_adapters import (
    CANONICAL_FIELDS,
    FIELD_LABELS,
    REQUIRED_FIELDS,
    get_adapter,
)

router = APIRouter(prefix="/api/imports", tags=["imports"])

PREVIEW_ROW_LIMIT = 20


def _staging_dir() -> Path:
    directory = Path(get_settings().upload_dir)
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def _staged_paths(staging_id: str) -> tuple[Path, Path]:
    directory = _staging_dir()
    return directory / f"{staging_id}.xlsx", directory / f"{staging_id}.json"


@router.post("/preview", response_model=ImportPreviewOut)
async def preview(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    settings: AppSetting = Depends(app_settings),
    _user: User = Depends(get_current_user),
) -> ImportPreviewOut:
    if not (file.filename or "").lower().endswith((".xlsx", ".xlsm")):
        raise HTTPException(status_code=400, detail="Please upload an .xlsx file exported from ClickTime.")

    staging_id = uuid.uuid4().hex
    file_path, meta_path = _staged_paths(staging_id)
    file_path.write_bytes(await file.read())
    meta_path.write_text(json.dumps({"file_name": file.filename}))

    adapter = get_adapter()
    try:
        parsed = adapter.parse(file_path)
    except Exception as exc:  # noqa: BLE001 - surfaced to the user verbatim
        file_path.unlink(missing_ok=True)
        meta_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Could not read the workbook: {exc}") from exc

    mapped = importer.apply_mapping(parsed.rows, parsed.suggested_mapping)
    validation = importer.validate_rows(mapped, settings)
    return ImportPreviewOut(
        staging_id=staging_id,
        file_name=file.filename or "upload.xlsx",
        headers=parsed.headers,
        suggested_mapping=parsed.suggested_mapping,
        canonical_fields=CANONICAL_FIELDS,
        field_labels=FIELD_LABELS,
        required_fields=REQUIRED_FIELDS,
        sample_rows=[
            {key: (str(value) if value is not None else None) for key, value in row.items()}
            for row in parsed.rows[:PREVIEW_ROW_LIMIT]
        ],
        row_count=len(parsed.rows),
        valid_row_count=len(validation.valid_rows),
        error_row_count=validation.error_rows,
        warning_count=sum(1 for issue in validation.issues if issue.severity == "warning"),
        leave_row_count=sum(
            1 for _, row in validation.valid_rows if importer.is_leave_row(row, settings)
        ),
        validation_preview=[
            {
                "row_number": issue.row_number,
                "severity": issue.severity,
                "code": issue.code,
                "message": issue.message,
            }
            for issue in validation.issues[:100]
        ],
    )


@router.post("/commit", response_model=ImportDetailOut, status_code=status.HTTP_201_CREATED)
def commit(
    payload: ImportCommitRequest,
    db: Session = Depends(get_db),
    settings: AppSetting = Depends(app_settings),
    user: User = Depends(get_current_user),
) -> ImportDetailOut:
    file_path, meta_path = _staged_paths(payload.staging_id)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Staged upload not found; please upload the file again.")
    file_name = json.loads(meta_path.read_text()).get("file_name") if meta_path.exists() else file_path.name

    try:
        batch = importer.run_import(
            db,
            path=file_path,
            file_name=file_name or file_path.name,
            mapping={header: field for header, field in payload.mapping.items() if field},
            settings=settings,
            user_id=user.id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    db.commit()

    batch = db.scalars(
        select(ImportBatch).options(selectinload(ImportBatch.issues)).where(ImportBatch.id == batch.id)
    ).one()
    file_path.unlink(missing_ok=True)
    meta_path.unlink(missing_ok=True)
    return ImportDetailOut.model_validate(batch)


@router.get("", response_model=list[ImportOut])
def list_imports(db: Session = Depends(get_db), _user: User = Depends(get_current_user)) -> list[ImportOut]:
    batches = db.scalars(select(ImportBatch).order_by(ImportBatch.uploaded_at.desc())).all()
    return [ImportOut.model_validate(batch) for batch in batches]


@router.get("/{import_id}", response_model=ImportDetailOut)
def get_import(
    import_id: int, db: Session = Depends(get_db), _user: User = Depends(get_current_user)
) -> ImportDetailOut:
    batch = db.scalars(
        select(ImportBatch).options(selectinload(ImportBatch.issues)).where(ImportBatch.id == import_id)
    ).first()
    if batch is None:
        raise HTTPException(status_code=404, detail="Import not found")
    return ImportDetailOut.model_validate(batch)
