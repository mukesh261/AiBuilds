export type Health = 'on_track' | 'at_risk' | 'over_budget' | 'no_budget'

export interface ProjectSummary {
  project_id: number
  project_name: string
  program_id: number | null
  program_name: string | null
  status: string
  start_date: string | null
  target_end_date: string | null
  approved_budget: string | null
  actual_cost: string
  hours: string
  unrated_hours: string
  blended_hours: string
  blended_cost: string
  entry_count: number
  first_entry_date: string | null
  last_entry_date: string | null
  burn_pct: string | null
  remaining_budget: string | null
  elapsed_pct: string | null
  projected_cost_at_completion: string | null
  variance_amount: string | null
  variance_pct: string | null
  health: Health
}

export interface ProgramSummary {
  program_id: number
  program_name: string
  description: string | null
  project_count: number
  approved_budget: string | null
  actual_cost: string
  hours: string
  unrated_hours: string
  burn_pct: string | null
  remaining_budget: string | null
  elapsed_pct: string | null
  projected_cost_at_completion: string | null
  variance_amount: string | null
  variance_pct: string | null
  health: Health
  projects: ProjectSummary[]
}

export interface TrendPoint {
  month: string
  hours: string
  cost: string
  cumulative_cost: string
}

export interface BreakdownRow {
  dimension: string
  key: string | number | null
  label: string
  hours: string
  cost: string
  unrated_hours: string
  blended_hours: string
  entry_count: number
}

export interface Overview {
  as_of: string
  project_count: number
  total_budget: string
  total_actual_cost: string
  total_hours: string
  unrated_hours: string
  unrated_entry_count: number
  projects_without_budget: { project_id: number; project_name: string }[]
  needs_attention: ProjectSummary[]
  status_counts: Record<string, number>
}

export interface UtilizationRow {
  employee_id: number
  full_name: string
  total_hours: string
  project_hours: string
  leave_hours: string
  cost: string
  unrated_hours: string
  blended_hours: string
  avg_fte: string | null
  project_count: number
  utilization_pct: string | null
}

export interface UnratedRow {
  employee_id: number
  full_name: string
  project_id: number | null
  project_name: string | null
  hours: string
  entry_count: number
}

export interface TimeEntryRow {
  id: number
  entry_date: string
  month: string | null
  employee_id: number
  project_id: number | null
  hours: string
  fte: string | null
  task_name: string | null
  application_service_name: string | null
  work_type: string | null
  sub_work_type: string | null
  leave_type: string | null
  is_leave: boolean
  manager: string | null
  team: string | null
  emp_type: string | null
  employment_type: string | null
  business_unit: string | null
  cost_center: string | null
  division: string | null
  region: string | null
  cost_rate: string | null
  cost_amount: string | null
  rate_source: string
  import_id: number | null
  employee_name: string
  project_name: string | null
  program_id: number | null
  program_name: string | null
}

export interface TimeEntryPage {
  total: number
  limit: number
  offset: number
  items: TimeEntryRow[]
}

export interface FilterOptions {
  projects: { id: number; name: string; program_id: number | null }[]
  programs: { id: number; name: string }[]
  employees: { id: number; name: string }[]
  application_service_names: string[]
  business_units: string[]
  divisions: string[]
  regions: string[]
  cost_centers: string[]
  teams: string[]
  managers: string[]
  work_types: string[]
  sub_work_types: string[]
  emp_types: string[]
  employment_types: string[]
  task_names: string[]
}

export interface EmployeeRate {
  id: number
  employee_id: number
  cost_rate: string
  effective_from: string
  effective_to: string | null
  source: string | null
  notes: string | null
}

export interface Employee {
  id: number
  full_name: string
  current_manager: string | null
  current_emp_type: string | null
  current_employment_type: string | null
  current_team: string | null
  current_business_unit: string | null
  current_cost_center: string | null
  current_division: string | null
  current_region: string | null
  rates: EmployeeRate[]
}

export interface BlendedRate {
  id: number
  role_key: string
  location_key: string
  cost_rate: string
  effective_from: string
  effective_to: string | null
  source: string | null
  notes: string | null
}

export interface Project {
  id: number
  name: string
  program_id: number | null
  status: string
  start_date: string | null
  target_end_date: string | null
  approved_budget: string | null
}

export interface Program {
  id: number
  name: string
  description: string | null
  projects: Project[]
}

export interface ImportIssue {
  id: number
  row_number: number
  severity: string
  code: string
  message: string
  raw_row: Record<string, unknown> | null
}

export interface ImportBatch {
  id: number
  source: string
  file_name: string
  uploaded_at: string
  period_start: string | null
  period_end: string | null
  rows_total: number
  rows_imported: number
  rows_updated: number
  rows_excluded_leave: number
  rows_flagged: number
  status: string
  column_mapping: Record<string, string>
  error_summary: Record<string, unknown> | null
  user: { id: number; email: string; name: string | null } | null
  issues?: ImportIssue[]
}

export interface ImportPreview {
  staging_id: string
  file_name: string
  headers: string[]
  suggested_mapping: Record<string, string>
  canonical_fields: string[]
  field_labels: Record<string, string>
  required_fields: string[]
  sample_rows: Record<string, string | null>[]
  row_count: number
  valid_row_count: number
  error_row_count: number
  warning_count: number
  leave_row_count: number
  validation_preview: { row_number: number; severity: string; code: string; message: string }[]
}

export interface AppSettings {
  id: number
  at_risk_burn_delta_pct: string
  over_budget_pct: string
  projection_window_weeks: number
  leave_work_types: string[]
  role_source_columns: string[]
  location_source_column: string
}

export interface BulkImportResult {
  created: number
  updated: number
  skipped: number
  errors: string[]
}
