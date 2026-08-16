import { useState } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { ComposedChart } from 'recharts'

import { EntriesTable } from '../components/EntriesTable'
import { FilterBar } from '../components/FilterBar'
import { Breadcrumbs, BurnBar, ErrorBox, HealthBadge, Kpi, Loading, Panel } from '../components/ui'
import { downloadFile } from '../lib/api'
import { filterSearch, withFilters } from '../lib/filters'
import { fmtDate, fmtHours, fmtMoney, fmtPct, num } from '../lib/format'
import { BreakdownRow, ProjectSummary, TrendPoint } from '../lib/types'
import { useApi } from '../lib/useApi'

interface Detail {
  summary: ProjectSummary
  trend: TrendPoint[]
  breakdowns: Record<string, BreakdownRow[]>
  unrated: { employee_id: number; full_name: string; hours: string; entry_count: number }[]
}

const DIMENSION_LABELS: Record<string, string> = {
  employee: 'Employee',
  task: 'Task',
  work_type: 'Work type',
  sub_work_type: 'Sub work type',
  application_service_name: 'App/service',
  team: 'Team',
}

export default function ProjectDetail() {
  const { projectId } = useParams()
  const location = useLocation()
  const params = new URLSearchParams(location.search)
  const search = filterSearch(params)
  const detail = useApi<Detail>(withFilters(`/api/dashboard/projects/${projectId}`, params))
  const [dimension, setDimension] = useState('employee')
  const [exportError, setExportError] = useState<string | null>(null)

  const summary = detail.data?.summary
  const rows = detail.data?.breakdowns?.[dimension] ?? []
  const trendData = (detail.data?.trend ?? []).map((point) => ({
    month: point.month,
    cost: num(point.cost) ?? 0,
    cumulative: num(point.cumulative_cost) ?? 0,
    hours: num(point.hours) ?? 0,
  }))

  async function download(fmt: 'xlsx' | 'pdf') {
    setExportError(null)
    try {
      const path = withFilters(`/api/exports/projects/${projectId}?fmt=${fmt}`, params)
      await downloadFile(path, `project-${projectId}.${fmt}`)
    } catch (err) {
      setExportError((err as Error).message)
    }
  }

  return (
    <>
      <Breadcrumbs
        items={[
          { label: 'Portfolio', to: `/${search}` },
          ...(summary?.program_id
            ? [{ label: summary.program_name ?? 'Program', to: `/programs/${summary.program_id}${search}` }]
            : []),
          { label: summary?.project_name ?? `Project ${projectId}` },
        ]}
      />
      <div className="page-head">
        <div>
          <h2>{summary?.project_name ?? 'Project'}</h2>
          <div className="sub">
            {summary ? (
              <>
                {summary.status} · {fmtDate(summary.start_date)} → {fmtDate(summary.target_end_date)} ·{' '}
                {summary.program_id ? (
                  <Link to={`/programs/${summary.program_id}${search}`}>{summary.program_name}</Link>
                ) : (
                  'no program'
                )}
              </>
            ) : null}
          </div>
        </div>
        <div className="actions">
          <button onClick={() => download('xlsx')}>Export Excel</button>
          <button onClick={() => download('pdf')}>Export PDF</button>
        </div>
      </div>

      <FilterBar hiddenKeys={['project_ids', 'program_ids']} />
      <ErrorBox message={detail.error ?? exportError} />
      <Loading loading={detail.loading} />

      {summary ? (
        <>
          <div className="kpis">
            <Kpi label="Approved budget" value={fmtMoney(summary.approved_budget)} />
            <Kpi label="Actual cost" value={fmtMoney(summary.actual_cost)} hint={`${summary.entry_count} costed entries`} />
            <Kpi label="Remaining" value={fmtMoney(summary.remaining_budget)} />
            <Kpi label="Burn" value={fmtPct(summary.burn_pct)} hint={`${fmtPct(summary.elapsed_pct)} of schedule elapsed`} />
            <Kpi
              label="Projected at completion"
              value={fmtMoney(summary.projected_cost_at_completion)}
              hint="Run-rate estimate from recent burn"
            />
            <Kpi
              label="Variance"
              value={fmtMoney(summary.variance_amount)}
              hint={`${fmtPct(summary.variance_pct)} vs budget`}
            />
            <Kpi label="Hours" value={fmtHours(summary.hours)} hint={`${fmtHours(summary.blended_hours)} on blended rates`} />
            <Kpi label="Unrated hours" value={fmtHours(summary.unrated_hours)} hint="Excluded from actual cost" />
          </div>

          <Panel
            title="Budget status"
            action={<HealthBadge health={summary.health} />}
            note={`Entries ${fmtDate(summary.first_entry_date)} → ${fmtDate(summary.last_entry_date)}`}
          >
            <BurnBar pct={summary.burn_pct} />
          </Panel>

          <div className="grid2">
            <Panel title="Monthly burn and cumulative cost" note="Bars: monthly cost. Line: cumulative cost.">
              <div className="chart">
                <ResponsiveContainer width="100%" height="100%">
                  <ComposedChart data={trendData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="month" />
                    <YAxis />
                    <Tooltip formatter={(value: number) => fmtMoney(value)} />
                    <Legend />
                    <Bar dataKey="cost" name="Monthly cost" fill="#1f4fd8" />
                    <Line type="monotone" dataKey="cumulative" name="Cumulative" stroke="#147d4b" dot={false} />
                  </ComposedChart>
                </ResponsiveContainer>
              </div>
            </Panel>

            <Panel title="Hours by month">
              <div className="chart">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={trendData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="month" />
                    <YAxis />
                    <Tooltip formatter={(value: number) => `${value} h`} />
                    <Bar dataKey="hours" name="Hours" fill="#7a5af8" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Panel>
          </div>

          <Panel title="Cost breakdown">
            <div className="tabs">
              {Object.keys(DIMENSION_LABELS).map((key) => (
                <button
                  key={key}
                  className={key === dimension ? 'active' : ''}
                  onClick={() => setDimension(key)}
                  disabled={!detail.data?.breakdowns?.[key]}
                >
                  {DIMENSION_LABELS[key]}
                </button>
              ))}
            </div>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>{DIMENSION_LABELS[dimension]}</th>
                    <th className="num">Hours</th>
                    <th className="num">Cost</th>
                    <th className="num">Unrated h</th>
                    <th className="num">Blended h</th>
                    <th className="num">Entries</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {rows.map((row) => (
                    <tr key={`${row.dimension}-${row.key}`}>
                      <td>{row.label}</td>
                      <td className="num">{fmtHours(row.hours)}</td>
                      <td className="num">{fmtMoney(row.cost)}</td>
                      <td className="num">{fmtHours(row.unrated_hours)}</td>
                      <td className="num">{fmtHours(row.blended_hours)}</td>
                      <td className="num">{row.entry_count}</td>
                      <td>
                        {dimension === 'employee' ? (
                          <Link
                            to={withFilters(`/time-entries`, (() => {
                              const next = new URLSearchParams(params)
                              next.set('project_ids', String(projectId))
                              next.set('employee_ids', String(row.key))
                              return next
                            })())}
                          >
                            View entries
                          </Link>
                        ) : null}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>

          {detail.data && detail.data.unrated.length > 0 ? (
            <Panel title="Unrated hours on this project" note="No employee rate and no matching blended rate — excluded from actual cost.">
              <table>
                <thead>
                  <tr>
                    <th>Employee</th>
                    <th className="num">Hours</th>
                    <th className="num">Entries</th>
                  </tr>
                </thead>
                <tbody>
                  {detail.data.unrated.map((row) => (
                    <tr key={row.employee_id}>
                      <td>{row.full_name}</td>
                      <td className="num">{fmtHours(row.hours)}</td>
                      <td className="num">{row.entry_count}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Panel>
          ) : null}

          <Panel title="Recent time entries" note="Click Rollup on any row to trace it up to its project and program.">
            <EntriesTable
              path={withFilters(
                `/api/dashboard/time-entries?limit=50&include_leave=false`,
                (() => {
                  const next = new URLSearchParams(params)
                  next.set('project_ids', String(projectId))
                  return next
                })(),
              )}
              filterSearch={search}
            />
          </Panel>
        </>
      ) : null}
    </>
  )
}
