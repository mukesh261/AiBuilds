from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import app_settings
from app.config import get_settings
from app.db import get_db
from app.models import AppSetting, BlendedRate, Employee, EmployeeRate, User
from app.schemas import (
    BlendedRateCreate,
    BlendedRateOut,
    BulkImportResult,
    EmployeeCreate,
    EmployeeDetailOut,
    EmployeeOut,
    EmployeeRateCreate,
    EmployeeRateOut,
)
from app.security import get_current_user
from app.services import bulk_rates, rates

router = APIRouter(prefix="/api", tags=["rate card"])


def _save_upload(file: UploadFile, contents: bytes) -> Path:
    directory = Path(get_settings().upload_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"rates-{uuid.uuid4().hex}.xlsx"
    path.write_bytes(contents)
    return path


@router.get("/employees", response_model=list[EmployeeOut])
def list_employees(db: Session = Depends(get_db), _user: User = Depends(get_current_user)) -> list[EmployeeOut]:
    employees = db.scalars(
        select(Employee).options(selectinload(Employee.rates)).order_by(Employee.full_name)
    ).all()
    return [EmployeeOut.model_validate(employee) for employee in employees]


@router.post("/employees", response_model=EmployeeOut, status_code=status.HTTP_201_CREATED)
def create_employee(
    payload: EmployeeCreate, db: Session = Depends(get_db), _user: User = Depends(get_current_user)
) -> EmployeeOut:
    if db.scalars(select(Employee).where(Employee.full_name == payload.full_name)).first():
        raise HTTPException(status_code=409, detail="An employee with that name already exists.")
    employee = Employee(**payload.model_dump())
    db.add(employee)
    db.commit()
    db.refresh(employee)
    return EmployeeOut.model_validate(employee)


@router.get("/employees/{employee_id}", response_model=EmployeeDetailOut)
def get_employee(
    employee_id: int, db: Session = Depends(get_db), _user: User = Depends(get_current_user)
) -> EmployeeDetailOut:
    employee = db.scalars(
        select(Employee)
        .options(selectinload(Employee.rates), selectinload(Employee.attribute_versions))
        .where(Employee.id == employee_id)
    ).first()
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found")
    return EmployeeDetailOut.model_validate(employee)


@router.patch("/employees/{employee_id}", response_model=EmployeeOut)
def update_employee(
    employee_id: int,
    payload: EmployeeCreate,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> EmployeeOut:
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found")
    for key, value in payload.model_dump().items():
        setattr(employee, key, value)
    db.commit()
    db.refresh(employee)
    return EmployeeOut.model_validate(employee)


@router.post("/employees/{employee_id}/rates", response_model=EmployeeRateOut, status_code=status.HTTP_201_CREATED)
def create_employee_rate(
    employee_id: int,
    payload: EmployeeRateCreate,
    db: Session = Depends(get_db),
    settings: AppSetting = Depends(app_settings),
    _user: User = Depends(get_current_user),
) -> EmployeeRateOut:
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found")
    existing = db.scalars(select(EmployeeRate).where(EmployeeRate.employee_id == employee_id)).all()
    if any(rate.effective_from == payload.effective_from for rate in existing):
        raise HTTPException(status_code=409, detail="A rate with that effective date already exists.")
    bulk_rates.close_open_rate(existing, payload.effective_from)
    rate = EmployeeRate(employee_id=employee_id, source="manual", **payload.model_dump())
    db.add(rate)
    db.flush()
    rates.recost_all_entries(db, settings)
    db.commit()
    db.refresh(rate)
    return EmployeeRateOut.model_validate(rate)


@router.delete("/employee-rates/{rate_id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response, response_model=None)
def delete_employee_rate(
    rate_id: int,
    db: Session = Depends(get_db),
    settings: AppSetting = Depends(app_settings),
    _user: User = Depends(get_current_user),
) -> None:
    rate = db.get(EmployeeRate, rate_id)
    if rate is None:
        raise HTTPException(status_code=404, detail="Rate not found")
    db.delete(rate)
    db.flush()
    rates.recost_all_entries(db, settings)
    db.commit()


@router.post("/employee-rates/bulk-import", response_model=BulkImportResult)
async def bulk_import_employee_rates(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    settings: AppSetting = Depends(app_settings),
    _user: User = Depends(get_current_user),
) -> BulkImportResult:
    path = _save_upload(file, await file.read())
    try:
        result = bulk_rates.import_employee_rates(db, path)
        rates.recost_all_entries(db, settings)
        db.commit()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        path.unlink(missing_ok=True)
    return BulkImportResult(**result)


@router.get("/blended-rates", response_model=list[BlendedRateOut])
def list_blended_rates(db: Session = Depends(get_db), _user: User = Depends(get_current_user)) -> list[BlendedRateOut]:
    items = db.scalars(
        select(BlendedRate).order_by(BlendedRate.role_key, BlendedRate.location_key, BlendedRate.effective_from)
    ).all()
    return [BlendedRateOut.model_validate(item) for item in items]


@router.post("/blended-rates", response_model=BlendedRateOut, status_code=status.HTTP_201_CREATED)
def create_blended_rate(
    payload: BlendedRateCreate,
    db: Session = Depends(get_db),
    settings: AppSetting = Depends(app_settings),
    _user: User = Depends(get_current_user),
) -> BlendedRateOut:
    existing = db.scalars(
        select(BlendedRate).where(
            BlendedRate.role_key == payload.role_key, BlendedRate.location_key == payload.location_key
        )
    ).all()
    if any(rate.effective_from == payload.effective_from for rate in existing):
        raise HTTPException(status_code=409, detail="A blended rate with that effective date already exists.")
    bulk_rates.close_open_rate(existing, payload.effective_from)
    rate = BlendedRate(source="manual", **payload.model_dump())
    db.add(rate)
    db.flush()
    rates.recost_all_entries(db, settings)
    db.commit()
    db.refresh(rate)
    return BlendedRateOut.model_validate(rate)


@router.delete("/blended-rates/{rate_id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response, response_model=None)
def delete_blended_rate(
    rate_id: int,
    db: Session = Depends(get_db),
    settings: AppSetting = Depends(app_settings),
    _user: User = Depends(get_current_user),
) -> None:
    rate = db.get(BlendedRate, rate_id)
    if rate is None:
        raise HTTPException(status_code=404, detail="Blended rate not found")
    db.delete(rate)
    db.flush()
    rates.recost_all_entries(db, settings)
    db.commit()


@router.post("/blended-rates/bulk-import", response_model=BulkImportResult)
async def bulk_import_blended_rates(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    settings: AppSetting = Depends(app_settings),
    _user: User = Depends(get_current_user),
) -> BulkImportResult:
    path = _save_upload(file, await file.read())
    try:
        result = bulk_rates.import_blended_rates(db, path)
        rates.recost_all_entries(db, settings)
        db.commit()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        path.unlink(missing_ok=True)
    return BulkImportResult(**result)
