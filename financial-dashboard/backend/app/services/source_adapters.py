"""Import source adapters.

An adapter turns an uploaded file into a list of raw ``dict`` rows keyed by the
app's canonical field names, using a column mapping the user can confirm or
adjust in the UI. Adding another time-tracking source later means adding another
adapter, not changing the import pipeline.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from openpyxl import load_workbook

CANONICAL_FIELDS: list[str] = [
    "month",
    "entry_date",
    "full_name",
    "manager",
    "emp_type",
    "employment_type",
    "application_service_name",
    "project_name",
    "hours",
    "fte",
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
]

REQUIRED_FIELDS: list[str] = ["entry_date", "full_name", "hours"]

FIELD_LABELS: dict[str, str] = {
    "month": "Month",
    "entry_date": "Entry Date",
    "full_name": "Full name",
    "manager": "Manager",
    "emp_type": "EMP TYPE",
    "employment_type": "Employment type",
    "application_service_name": "Application/service name",
    "project_name": "Project name",
    "hours": "Hours",
    "fte": "FTE",
    "task_name": "Task name",
    "team": "Team",
    "leave_type": "Leave type",
    "bu_allocation_rollup": "BU Allocation Rollup",
    "business_unit": "Business Unit",
    "cost_center": "Cost Center",
    "division": "DIVISION",
    "region": "Region",
    "work_type": "Work Type",
    "sub_work_type": "Sub work Type",
}

# Header spellings seen (or plausibly seen) in ClickTime exports, normalized.
HEADER_ALIASES: dict[str, str] = {
    "month": "month",
    "entry date": "entry_date",
    "date": "entry_date",
    "full name": "full_name",
    "employee": "full_name",
    "employee name": "full_name",
    "manager": "manager",
    "emp type": "emp_type",
    "employee type": "emp_type",
    "employment type": "employment_type",
    "application/service name": "application_service_name",
    "application service name": "application_service_name",
    "application name": "application_service_name",
    "service name": "application_service_name",
    "project name": "project_name",
    "project": "project_name",
    "hours": "hours",
    "fte": "fte",
    "task name": "task_name",
    "task": "task_name",
    "team": "team",
    "leave type": "leave_type",
    "bu allocation rollup": "bu_allocation_rollup",
    "business unit": "business_unit",
    "cost center": "cost_center",
    "cost centre": "cost_center",
    "division": "division",
    "region": "region",
    "work type": "work_type",
    "sub work type": "sub_work_type",
    "sub-work type": "sub_work_type",
}


def normalize_header(header: str) -> str:
    return " ".join(str(header).strip().lower().replace("_", " ").split())


@dataclass
class ParsedFile:
    headers: list[str]
    rows: list[dict[str, object]] = field(default_factory=list)
    suggested_mapping: dict[str, str] = field(default_factory=dict)


class SourceAdapter(Protocol):
    key: str

    def parse(self, path: Path) -> ParsedFile: ...


class ClickTimeXlsxAdapter:
    key = "clicktime_xlsx"

    def parse(self, path: Path) -> ParsedFile:
        workbook = load_workbook(filename=path, read_only=True, data_only=True)
        sheet = workbook.active
        rows_iter = sheet.iter_rows(values_only=True)
        try:
            header_row = next(rows_iter)
        except StopIteration as exc:
            workbook.close()
            raise ValueError("The uploaded file has no rows.") from exc

        headers = [("" if cell is None else str(cell).strip()) for cell in header_row]
        rows: list[dict[str, object]] = []
        for values in rows_iter:
            if values is None or all(value is None or str(value).strip() == "" for value in values):
                continue
            row: dict[str, object] = {}
            for index, header in enumerate(headers):
                if not header:
                    continue
                row[header] = values[index] if index < len(values) else None
            rows.append(row)
        workbook.close()

        suggested = {}
        for header in headers:
            canonical = HEADER_ALIASES.get(normalize_header(header))
            if canonical and canonical not in suggested.values():
                suggested[header] = canonical
        return ParsedFile(headers=[h for h in headers if h], rows=rows, suggested_mapping=suggested)


ADAPTERS: dict[str, SourceAdapter] = {ClickTimeXlsxAdapter.key: ClickTimeXlsxAdapter()}


def get_adapter(key: str = ClickTimeXlsxAdapter.key) -> SourceAdapter:
    if key not in ADAPTERS:
        raise ValueError(f"Unknown import source '{key}'")
    return ADAPTERS[key]


def coerce_date(value: object) -> dt.date | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%m-%d-%Y", "%d-%b-%Y", "%Y/%m/%d"):
        try:
            return dt.datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def coerce_decimal(value: object) -> float | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    try:
        return float(str(value).strip().replace(",", ""))
    except ValueError:
        return None


def coerce_text(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None
