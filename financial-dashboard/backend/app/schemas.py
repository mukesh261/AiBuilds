from __future__ import annotations

import datetime as dt
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- Auth --------------------------------------------------------------------


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class UserOut(ORMModel):
    id: int
    email: str
    name: str


# --- Settings ----------------------------------------------------------------


class AppSettingOut(ORMModel):
    id: int
    at_risk_burn_delta_pct: Decimal
    over_budget_pct: Decimal
    projection_window_weeks: int
    leave_work_types: list[str]
    role_source_columns: list[str]
    location_source_column: str


class AppSettingUpdate(BaseModel):
    at_risk_burn_delta_pct: Decimal | None = None
    over_budget_pct: Decimal | None = None
    projection_window_weeks: int | None = Field(default=None, ge=1, le=104)
    leave_work_types: list[str] | None = None
    role_source_columns: list[str] | None = None
    location_source_column: str | None = None


# --- Employees & rates -------------------------------------------------------


class EmployeeRateOut(ORMModel):
    id: int
    employee_id: int
    cost_rate: Decimal
    effective_from: dt.date
    effective_to: dt.date | None
    source: str
    notes: str | None


class EmployeeRateCreate(BaseModel):
    cost_rate: Decimal = Field(gt=0)
    effective_from: dt.date
    effective_to: dt.date | None = None
    notes: str | None = None


class EmployeeAttributeVersionOut(ORMModel):
    id: int
    effective_from: dt.date
    effective_to: dt.date | None
    manager: str | None
    emp_type: str | None
    employment_type: str | None
    team: str | None
    business_unit: str | None
    cost_center: str | None
    division: str | None
    region: str | None
    bu_allocation_rollup: str | None


class EmployeeOut(ORMModel):
    id: int
    full_name: str
    current_manager: str | None
    current_emp_type: str | None
    current_employment_type: str | None
    current_team: str | None
    current_business_unit: str | None
    current_cost_center: str | None
    current_division: str | None
    current_region: str | None
    rates: list[EmployeeRateOut] = []


class EmployeeDetailOut(EmployeeOut):
    attribute_versions: list[EmployeeAttributeVersionOut] = []


class EmployeeCreate(BaseModel):
    full_name: str
    current_manager: str | None = None
    current_emp_type: str | None = None
    current_employment_type: str | None = None
    current_team: str | None = None
    current_business_unit: str | None = None
    current_cost_center: str | None = None
    current_division: str | None = None
    current_region: str | None = None


class BlendedRateOut(ORMModel):
    id: int
    role_key: str
    location_key: str
    cost_rate: Decimal
    effective_from: dt.date
    effective_to: dt.date | None
    source: str
    notes: str | None


class BlendedRateCreate(BaseModel):
    role_key: str
    location_key: str
    cost_rate: Decimal = Field(gt=0)
    effective_from: dt.date
    effective_to: dt.date | None = None
    notes: str | None = None


# --- Projects & programs -----------------------------------------------------


class ProjectOut(ORMModel):
    id: int
    name: str
    program_id: int | None
    status: str
    start_date: dt.date | None
    target_end_date: dt.date | None
    approved_budget: Decimal | None


class ProjectCreate(BaseModel):
    name: str
    program_id: int | None = None
    status: str = "active"
    start_date: dt.date | None = None
    target_end_date: dt.date | None = None
    approved_budget: Decimal | None = None


class ProjectUpdate(BaseModel):
    name: str | None = None
    program_id: int | None = None
    status: str | None = None
    start_date: dt.date | None = None
    target_end_date: dt.date | None = None
    approved_budget: Decimal | None = None


class ProgramOut(ORMModel):
    id: int
    name: str
    description: str | None
    projects: list[ProjectOut] = []


class ProgramCreate(BaseModel):
    name: str
    description: str | None = None


class ProgramUpdate(BaseModel):
    name: str | None = None
    description: str | None = None


class ProjectAssignment(BaseModel):
    project_ids: list[int]


# --- Imports -----------------------------------------------------------------


class ImportPreviewOut(BaseModel):
    staging_id: str
    file_name: str
    headers: list[str]
    suggested_mapping: dict[str, str]
    canonical_fields: list[str]
    field_labels: dict[str, str]
    required_fields: list[str]
    sample_rows: list[dict]
    row_count: int
    valid_row_count: int
    error_row_count: int
    warning_count: int
    leave_row_count: int
    validation_preview: list[dict]


class ImportCommitRequest(BaseModel):
    staging_id: str
    mapping: dict[str, str]


class ImportIssueOut(ORMModel):
    id: int
    row_number: int
    severity: str
    code: str
    message: str
    raw_row: dict


class ImportOut(ORMModel):
    id: int
    source: str
    file_name: str
    uploaded_at: dt.datetime
    period_start: dt.date | None
    period_end: dt.date | None
    rows_total: int
    rows_imported: int
    rows_updated: int
    rows_excluded_leave: int
    rows_flagged: int
    status: str
    column_mapping: dict
    error_summary: dict
    user: UserOut | None = None


class ImportDetailOut(ImportOut):
    issues: list[ImportIssueOut] = []


# --- Time entries ------------------------------------------------------------


class TimeEntryOut(ORMModel):
    id: int
    entry_date: dt.date
    month: str | None
    employee_id: int
    project_id: int | None
    hours: Decimal
    fte: Decimal | None
    task_name: str | None
    application_service_name: str | None
    work_type: str | None
    sub_work_type: str | None
    leave_type: str | None
    is_leave: bool
    manager: str | None
    team: str | None
    emp_type: str | None
    employment_type: str | None
    business_unit: str | None
    cost_center: str | None
    division: str | None
    region: str | None
    cost_rate: Decimal | None
    cost_amount: Decimal | None
    rate_source: str
    import_id: int | None


class TimeEntryRow(TimeEntryOut):
    employee_name: str
    project_name: str | None
    program_id: int | None
    program_name: str | None


class TimeEntryPage(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[TimeEntryRow]


class BulkImportResult(BaseModel):
    created: int
    updated: int
    skipped: int
    errors: list[str]
