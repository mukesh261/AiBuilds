"""Bulk Excel import for the employee rate card and the blended rate table."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal
from pathlib import Path

from openpyxl import load_workbook
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import BlendedRate, Employee, EmployeeRate
from app.services.importer import get_or_create_employee
from app.services.source_adapters import coerce_date, coerce_decimal, coerce_text, normalize_header

EMPLOYEE_RATE_ALIASES = {
    "full name": "full_name",
    "employee": "full_name",
    "cost rate": "cost_rate",
    "rate": "cost_rate",
    "hourly cost": "cost_rate",
    "effective from": "effective_from",
    "effective to": "effective_to",
    "notes": "notes",
}

BLENDED_RATE_ALIASES = {
    "role": "role_key",
    "role key": "role_key",
    "location": "location_key",
    "location key": "location_key",
    "cost rate": "cost_rate",
    "rate": "cost_rate",
    "effective from": "effective_from",
    "effective to": "effective_to",
    "notes": "notes",
}


def _read_rows(path: Path, aliases: dict[str, str]) -> list[dict]:
    workbook = load_workbook(filename=path, read_only=True, data_only=True)
    sheet = workbook.active
    rows_iter = sheet.iter_rows(values_only=True)
    try:
        header_row = next(rows_iter)
    except StopIteration as exc:
        workbook.close()
        raise ValueError("The uploaded file has no rows.") from exc
    headers = [aliases.get(normalize_header(cell)) if cell is not None else None for cell in header_row]
    rows: list[dict] = []
    for values in rows_iter:
        if values is None or all(value is None or str(value).strip() == "" for value in values):
            continue
        row: dict[str, object] = {}
        for index, key in enumerate(headers):
            if key:
                row[key] = values[index] if index < len(values) else None
        rows.append(row)
    workbook.close()
    return rows


def close_open_rate(existing: list, effective_from: dt.date) -> None:
    """A new rate closes the previous open-ended one the day before it starts."""
    for rate in existing:
        if rate.effective_to is None and rate.effective_from < effective_from:
            rate.effective_to = effective_from - dt.timedelta(days=1)


def import_employee_rates(db: Session, path: Path) -> dict:
    rows = _read_rows(path, EMPLOYEE_RATE_ALIASES)
    created = updated = skipped = 0
    errors: list[str] = []
    for index, row in enumerate(rows, start=2):
        full_name = coerce_text(row.get("full_name"))
        cost_rate = coerce_decimal(row.get("cost_rate"))
        effective_from = coerce_date(row.get("effective_from"))
        if not full_name or cost_rate is None or effective_from is None:
            errors.append(f"Row {index}: needs Full name, Cost rate and Effective from.")
            skipped += 1
            continue
        if cost_rate <= 0:
            errors.append(f"Row {index}: cost rate must be greater than 0.")
            skipped += 1
            continue
        employee = get_or_create_employee(db, full_name)
        existing_rates = db.scalars(select(EmployeeRate).where(EmployeeRate.employee_id == employee.id)).all()
        match = next((rate for rate in existing_rates if rate.effective_from == effective_from), None)
        if match is not None:
            match.cost_rate = Decimal(str(cost_rate))
            match.effective_to = coerce_date(row.get("effective_to"))
            match.notes = coerce_text(row.get("notes"))
            match.source = "bulk_import"
            updated += 1
        else:
            close_open_rate(existing_rates, effective_from)
            db.add(
                EmployeeRate(
                    employee_id=employee.id,
                    cost_rate=Decimal(str(cost_rate)),
                    effective_from=effective_from,
                    effective_to=coerce_date(row.get("effective_to")),
                    notes=coerce_text(row.get("notes")),
                    source="bulk_import",
                )
            )
            created += 1
        db.flush()
    return {"created": created, "updated": updated, "skipped": skipped, "errors": errors}


def import_blended_rates(db: Session, path: Path) -> dict:
    rows = _read_rows(path, BLENDED_RATE_ALIASES)
    created = updated = skipped = 0
    errors: list[str] = []
    for index, row in enumerate(rows, start=2):
        role_key = coerce_text(row.get("role_key"))
        location_key = coerce_text(row.get("location_key"))
        cost_rate = coerce_decimal(row.get("cost_rate"))
        effective_from = coerce_date(row.get("effective_from"))
        if not role_key or not location_key or cost_rate is None or effective_from is None:
            errors.append(f"Row {index}: needs Role, Location, Cost rate and Effective from.")
            skipped += 1
            continue
        existing = db.scalars(
            select(BlendedRate).where(BlendedRate.role_key == role_key, BlendedRate.location_key == location_key)
        ).all()
        match = next((rate for rate in existing if rate.effective_from == effective_from), None)
        if match is not None:
            match.cost_rate = Decimal(str(cost_rate))
            match.effective_to = coerce_date(row.get("effective_to"))
            match.notes = coerce_text(row.get("notes"))
            match.source = "bulk_import"
            updated += 1
        else:
            close_open_rate(existing, effective_from)
            db.add(
                BlendedRate(
                    role_key=role_key,
                    location_key=location_key,
                    cost_rate=Decimal(str(cost_rate)),
                    effective_from=effective_from,
                    effective_to=coerce_date(row.get("effective_to")),
                    notes=coerce_text(row.get("notes")),
                    source="bulk_import",
                )
            )
            created += 1
        db.flush()
    return {"created": created, "updated": updated, "skipped": skipped, "errors": errors}


def employee_count(db: Session) -> int:
    return len(db.scalars(select(Employee)).all())
