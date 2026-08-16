import { useFilters, MultiFilterKey } from '../lib/filters'
import { useApi } from '../lib/useApi'
import { FilterOptions } from '../lib/types'

interface MultiSelectProps {
  label: string
  filterKey: MultiFilterKey
  options: { value: string; label: string }[]
}

export function FilterBar({ hiddenKeys = [] }: { hiddenKeys?: MultiFilterKey[] }) {
  const filters = useFilters()
  const { data } = useApi<FilterOptions>('/api/dashboard/filter-options')

  const MultiSelect = ({ label, filterKey, options }: MultiSelectProps) => (
    <div className="field">
      <label htmlFor={`filter-${filterKey}`}>{label}</label>
      <select
        id={`filter-${filterKey}`}
        multiple
        value={filters.values(filterKey)}
        onChange={(event) =>
          filters.setMulti(
            filterKey,
            Array.from(event.currentTarget.selectedOptions).map((option) => option.value),
          )
        }
      >
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </div>
  )

  const strings = (values: string[]) => values.map((value) => ({ value, label: value }))
  const visible = (key: MultiFilterKey) => !hiddenKeys.includes(key)

  return (
    <div className="panel">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
        <h3 style={{ margin: 0 }}>Filters {filters.activeCount ? `(${filters.activeCount} active)` : ''}</h3>
        <button onClick={filters.clear} disabled={!filters.activeCount}>
          Clear filters
        </button>
      </div>
      <div className="filters">
        <div className="field">
          <label htmlFor="filter-date-from">Date from</label>
          <input
            id="filter-date-from"
            type="date"
            value={filters.single('date_from')}
            onChange={(event) => filters.setSingle('date_from', event.currentTarget.value)}
          />
        </div>
        <div className="field">
          <label htmlFor="filter-date-to">Date to</label>
          <input
            id="filter-date-to"
            type="date"
            value={filters.single('date_to')}
            onChange={(event) => filters.setSingle('date_to', event.currentTarget.value)}
          />
        </div>
        {visible('program_ids') ? (
          <MultiSelect
            label="Program"
            filterKey="program_ids"
            options={(data?.programs ?? []).map((program) => ({ value: String(program.id), label: program.name }))}
          />
        ) : null}
        {visible('project_ids') ? (
          <MultiSelect
            label="Project"
            filterKey="project_ids"
            options={(data?.projects ?? []).map((project) => ({ value: String(project.id), label: project.name }))}
          />
        ) : null}
        {visible('employee_ids') ? (
          <MultiSelect
            label="Employee"
            filterKey="employee_ids"
            options={(data?.employees ?? []).map((employee) => ({ value: String(employee.id), label: employee.name }))}
          />
        ) : null}
        <MultiSelect label="App/service" filterKey="application_service_names" options={strings(data?.application_service_names ?? [])} />
        <MultiSelect label="Team" filterKey="teams" options={strings(data?.teams ?? [])} />
        <MultiSelect label="Manager" filterKey="managers" options={strings(data?.managers ?? [])} />
        <MultiSelect label="Business unit" filterKey="business_units" options={strings(data?.business_units ?? [])} />
        <MultiSelect label="Division" filterKey="divisions" options={strings(data?.divisions ?? [])} />
        <MultiSelect label="Region" filterKey="regions" options={strings(data?.regions ?? [])} />
        <MultiSelect label="Cost center" filterKey="cost_centers" options={strings(data?.cost_centers ?? [])} />
        <MultiSelect label="Work type" filterKey="work_types" options={strings(data?.work_types ?? [])} />
        <MultiSelect label="Sub work type" filterKey="sub_work_types" options={strings(data?.sub_work_types ?? [])} />
        <MultiSelect label="Emp type" filterKey="emp_types" options={strings(data?.emp_types ?? [])} />
        <MultiSelect label="Employment" filterKey="employment_types" options={strings(data?.employment_types ?? [])} />
        <MultiSelect label="Task" filterKey="task_names" options={strings(data?.task_names ?? [])} />
      </div>
      <div className="panel-note" style={{ marginTop: 8 }}>
        Filters stay applied while you drill down and are carried by breadcrumb links and exports.
      </div>
    </div>
  )
}
