"""ClickTime import pipeline: validate -> upsert reference data -> dedupe -> audit."""

from __future__ import annotations

import datetime as dt
import hashlib
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    AppSetting,
    Employee,
    EmployeeAttributeVersion,
    ImportBatch,
    Project,
    TimeEntry,
    TimeEntryIssue,
)
from app.services import rates
from app.services.source_adapters import (
    REQUIRED_FIELDS,
    coerce_date,
    coerce_decimal,
    coerce_text,
    get_adapter,
)

ATTRIBUTE_FIELDS = [
    "manager",
    "emp_type",
    "employment_type",
    "team",
    "business_unit",
    "cost_center",
    "division",
    "region",
    "bu_allocation_rollup",
]


@dataclass
class RowIssue:
    row_number: int
    severity: str
    code: str
    message: str
    raw_row: dict


@dataclass
class ValidationResult:
    valid_rows: list[tuple[int, dict]] = field(default_factory=list)
    issues: list[RowIssue] = field(default_factory=list)

    @property
    def error_rows(self) -> int:
        return len({issue.row_number for issue in self.issues if issue.severity == "error"})


def is_leave_row(row: dict, settings: AppSetting) -> bool:
    """Leave/overhead rows are imported but excluded from project cost."""
    if row.get("leave_type"):
        return True
    work_type = (row.get("work_type") or "").strip().lower()
    return any(work_type == candidate.strip().lower() for candidate in settings.leave_work_types)


def apply_mapping(raw_rows: list[dict], mapping: dict[str, str]) -> list[dict]:
    """Translate source headers to canonical fields using the confirmed mapping."""
    mapped_rows: list[dict] = []
    for raw in raw_rows:
        row: dict[str, object] = {}
        for header, canonical in mapping.items():
            if not canonical:
                continue
            row[canonical] = raw.get(header)
        mapped_rows.append(row)
    return mapped_rows


def normalize_row(row: dict) -> dict:
    normalized: dict[str, object] = {
        "entry_date": coerce_date(row.get("entry_date")),
        "hours": coerce_decimal(row.get("hours")),
        "fte": coerce_decimal(row.get("fte")),
    }
    for key in (
        "month",
        "full_name",
        "manager",
        "emp_type",
        "employment_type",
        "application_service_name",
        "project_name",
        "task_name",
        "team",
        "leave_type",
        "bu_allocation_rollup",
        "business_unit",
        "cost_center",
        "division",
        "region",
        "work_type",
        "sub_work_type",
    ):
        normalized[key] = coerce_text(row.get(key))
    return normalized


def validate_rows(mapped_rows: list[dict], settings: AppSetting) -> ValidationResult:
    result = ValidationResult()
    for index, row in enumerate(mapped_rows, start=2):  # row 1 is the header
        normalized = normalize_row(row)
        raw_for_log = {key: (value.isoformat() if isinstance(value, dt.date) else value) for key, value in row.items()}
        errors: list[RowIssue] = []

        if not normalized["full_name"]:
            errors.append(RowIssue(index, "error", "missing_employee", "Missing Full name.", raw_for_log))
        if normalized["entry_date"] is None:
            errors.append(
                RowIssue(index, "error", "bad_date", f"Unparseable Entry Date: {row.get('entry_date')!r}.", raw_for_log)
            )
        hours = normalized["hours"]
        if hours is None:
            errors.append(
                RowIssue(index, "error", "bad_hours", f"Unparseable Hours: {row.get('hours')!r}.", raw_for_log)
            )
        elif hours <= 0:
            errors.append(RowIssue(index, "error", "non_positive_hours", f"Hours must be > 0 (got {hours}).", raw_for_log))

        leave = is_leave_row(normalized, settings)
        if not leave and not normalized["project_name"]:
            errors.append(
                RowIssue(index, "error", "missing_project", "Missing Project name on a non-leave row.", raw_for_log)
            )

        if errors:
            result.issues.extend(errors)
            continue

        entry_date: dt.date = normalized["entry_date"]  # type: ignore[assignment]
        if normalized["month"]:
            expected = entry_date.strftime("%Y-%m")
            month_text = str(normalized["month"])
            if expected not in month_text and entry_date.strftime("%b") not in month_text:
                result.issues.append(
                    RowIssue(
                        index,
                        "warning",
                        "month_mismatch",
                        f"Month {month_text!r} disagrees with Entry Date {entry_date}; Entry Date wins.",
                        raw_for_log,
                    )
                )
        normalized["is_leave"] = leave
        result.valid_rows.append((index, normalized))
    return result


def reclassify_entries(db: Session, settings: AppSetting) -> int:
    """Re-apply leave/overhead classification to stored entries after a settings change."""
    entries = db.scalars(select(TimeEntry)).all()
    for entry in entries:
        entry.is_leave = is_leave_row({"leave_type": entry.leave_type, "work_type": entry.work_type}, settings)
    db.flush()
    return len(entries)


def build_dedupe_key(row: dict) -> str:
    parts = [
        (row.get("full_name") or "").strip().lower(),
        ((row.get("project_name") or "__leave__") if not row.get("is_leave") else "__leave__").strip().lower(),
        row["entry_date"].isoformat(),
        (row.get("task_name") or "").strip().lower(),
        (row.get("leave_type") or "").strip().lower(),
    ]
    return hashlib.sha256("||".join(parts).encode("utf-8")).hexdigest()


def get_or_create_employee(db: Session, full_name: str) -> Employee:
    employee = db.scalars(select(Employee).where(Employee.full_name == full_name)).first()
    if employee is None:
        employee = Employee(full_name=full_name)
        db.add(employee)
        db.flush()
    return employee


def get_or_create_project(db: Session, name: str) -> Project:
    project = db.scalars(select(Project).where(Project.name == name)).first()
    if project is None:
        # Auto-created so imported hours are never dropped; budget is filled in
        # from the admin screen and the project shows up as "needs setup".
        project = Project(name=name, status="active")
        db.add(project)
        db.flush()
    return project


def _attrs_from_row(row: dict) -> dict[str, str | None]:
    return {field_name: row.get(field_name) for field_name in ATTRIBUTE_FIELDS}


def upsert_attribute_version(db: Session, employee: Employee, on_date: dt.date, attrs: dict) -> None:
    """Maintain effective-dated employee attribute history (reorgs, manager changes)."""
    versions = db.scalars(
        select(EmployeeAttributeVersion)
        .where(EmployeeAttributeVersion.employee_id == employee.id)
        .order_by(EmployeeAttributeVersion.effective_from)
    ).all()

    def same(version: EmployeeAttributeVersion) -> bool:
        return all(getattr(version, key) == attrs.get(key) for key in ATTRIBUTE_FIELDS)

    covering = next(
        (
            version
            for version in versions
            if version.effective_from <= on_date and (version.effective_to is None or version.effective_to >= on_date)
        ),
        None,
    )

    if covering is not None:
        if same(covering):
            return
        if covering.effective_from == on_date:
            for key in ATTRIBUTE_FIELDS:
                setattr(covering, key, attrs.get(key))
        else:
            new_version = EmployeeAttributeVersion(
                employee_id=employee.id,
                effective_from=on_date,
                effective_to=covering.effective_to,
                **attrs,
            )
            covering.effective_to = on_date - dt.timedelta(days=1)
            db.add(new_version)
    else:
        later = [version for version in versions if version.effective_from > on_date]
        effective_to = min(v.effective_from for v in later) - dt.timedelta(days=1) if later else None
        db.add(
            EmployeeAttributeVersion(
                employee_id=employee.id, effective_from=on_date, effective_to=effective_to, **attrs
            )
        )
    db.flush()

    if not versions or on_date >= max(version.effective_from for version in versions):
        employee.current_manager = attrs.get("manager")
        employee.current_emp_type = attrs.get("emp_type")
        employee.current_employment_type = attrs.get("employment_type")
        employee.current_team = attrs.get("team")
        employee.current_business_unit = attrs.get("business_unit")
        employee.current_cost_center = attrs.get("cost_center")
        employee.current_division = attrs.get("division")
        employee.current_region = attrs.get("region")


def run_import(
    db: Session,
    *,
    path: Path,
    file_name: str,
    mapping: dict[str, str],
    settings: AppSetting,
    user_id: int | None,
    source: str = "clicktime_xlsx",
) -> ImportBatch:
    adapter = get_adapter(source)
    parsed = adapter.parse(path)
    missing = [field_name for field_name in REQUIRED_FIELDS if field_name not in mapping.values()]
    if missing:
        raise ValueError(f"Column mapping is missing required fields: {', '.join(missing)}")

    mapped_rows = apply_mapping(parsed.rows, mapping)
    validation = validate_rows(mapped_rows, settings)

    batch = ImportBatch(
        user_id=user_id,
        source=source,
        file_name=file_name,
        rows_total=len(mapped_rows),
        column_mapping=mapping,
        status="completed",
    )
    db.add(batch)
    db.flush()

    imported = updated = excluded_leave = 0
    dates: list[dt.date] = []

    for _row_number, row in validation.valid_rows:
        employee = get_or_create_employee(db, str(row["full_name"]))
        attrs = _attrs_from_row(row)
        entry_date: dt.date = row["entry_date"]  # type: ignore[assignment]
        upsert_attribute_version(db, employee, entry_date, attrs)

        project = None
        if not row["is_leave"] and row["project_name"]:
            project = get_or_create_project(db, str(row["project_name"]))

        dedupe_key = build_dedupe_key(row)
        entry = db.scalars(select(TimeEntry).where(TimeEntry.dedupe_key == dedupe_key)).first()
        if entry is None:
            entry = TimeEntry(dedupe_key=dedupe_key)
            db.add(entry)
            imported += 1
        else:
            updated += 1

        entry.import_id = batch.id
        entry.employee_id = employee.id
        entry.project_id = project.id if project else None
        entry.entry_date = entry_date
        entry.month = row.get("month") or entry_date.strftime("%Y-%m")
        entry.hours = Decimal(str(row["hours"]))
        entry.fte = Decimal(str(row["fte"])) if row.get("fte") is not None else None
        entry.task_name = row.get("task_name")
        entry.application_service_name = row.get("application_service_name")
        entry.work_type = row.get("work_type")
        entry.sub_work_type = row.get("sub_work_type")
        entry.leave_type = row.get("leave_type")
        entry.is_leave = bool(row["is_leave"])
        for key in ATTRIBUTE_FIELDS:
            setattr(entry, key, attrs.get(key))

        rates.resolve_entry_cost(db, entry, settings)
        if entry.is_leave:
            excluded_leave += 1
        dates.append(entry_date)

    for issue in validation.issues:
        db.add(
            TimeEntryIssue(
                import_id=batch.id,
                row_number=issue.row_number,
                severity=issue.severity,
                code=issue.code,
                message=issue.message,
                raw_row=issue.raw_row,
            )
        )

    error_counts: dict[str, int] = {}
    for issue in validation.issues:
        error_counts[issue.code] = error_counts.get(issue.code, 0) + 1

    batch.rows_imported = imported
    batch.rows_updated = updated
    batch.rows_excluded_leave = excluded_leave
    batch.rows_flagged = len(validation.issues)
    batch.period_start = min(dates) if dates else None
    batch.period_end = max(dates) if dates else None
    batch.error_summary = {"by_code": error_counts, "error_rows": validation.error_rows}
    if validation.error_rows and not validation.valid_rows:
        batch.status = "failed"
    elif validation.error_rows:
        batch.status = "completed_with_errors"
    db.flush()
    return batch
