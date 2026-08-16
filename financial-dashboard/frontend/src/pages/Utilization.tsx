import { Link, useLocation } from 'react-router-dom'

import { FilterBar } from '../components/FilterBar'
import { ErrorBox, Loading, Panel } from '../components/ui'
import { filterSearch, withFilters } from '../lib/filters'
import { fmtHours, fmtMoney, fmtNumber, fmtPct } from '../lib/format'
import { BreakdownRow, UnratedRow, UtilizationRow } from '../lib/types'
import { useApi } from '../lib/useApi'

export default function Utilization() {
  const location = useLocation()
  const params = new URLSearchParams(location.search)
  const search = filterSearch(params)
  const rows = useApi<UtilizationRow[]>(withFilters('/api/dashboard/utilization', params))
  const unrated = useApi<UnratedRow[]>(withFilters('/api/dashboard/unrated', params))
  const workTypes = useApi<BreakdownRow[]>(
    withFilters('/api/dashboard/breakdown?dimension=work_type&include_leave=true', params),
  )
  const subWorkTypes = useApi<BreakdownRow[]>(
    withFilters('/api/dashboard/breakdown?dimension=sub_work_type&include_leave=true', params),
  )

  return (
    <>
      <div className="page-head">
        <div>
          <h2>Employees &amp; utilization</h2>
          <div className="sub">
            Total logged hours including leave/overhead, project hours, and the effort mix behind them.
          </div>
        </div>
      </div>
      <FilterBar />
      <ErrorBox message={rows.error ?? unrated.error} />
      <Loading loading={rows.loading} />

      <Panel title="Per employee" note="Utilization % = project hours ÷ total logged hours.">
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Employee</th>
                <th className="num">Total hours</th>
                <th className="num">Project hours</th>
                <th className="num">Leave/overhead</th>
                <th className="num">Utilization</th>
                <th className="num">Avg FTE</th>
                <th className="num">Cost</th>
                <th className="num">Unrated h</th>
                <th className="num">Blended h</th>
                <th className="num">Projects</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {(rows.data ?? []).map((row) => (
                <tr key={row.employee_id}>
                  <td>{row.full_name}</td>
                  <td className="num">{fmtHours(row.total_hours)}</td>
                  <td className="num">{fmtHours(row.project_hours)}</td>
                  <td className="num">{fmtHours(row.leave_hours)}</td>
                  <td className="num">{fmtPct(row.utilization_pct)}</td>
                  <td className="num">{fmtNumber(row.avg_fte)}</td>
                  <td className="num">{fmtMoney(row.cost)}</td>
                  <td className="num">{fmtHours(row.unrated_hours)}</td>
                  <td className="num">{fmtHours(row.blended_hours)}</td>
                  <td className="num">{row.project_count}</td>
                  <td>
                    <Link
                      to={withFilters(
                        '/time-entries',
                        (() => {
                          const next = new URLSearchParams(params)
                          next.set('employee_ids', String(row.employee_id))
                          return next
                        })(),
                      )}
                    >
                      View entries
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>

      <div className="grid2">
        <Panel title="Effort mix by work type" note="Includes leave/overhead rows.">
          <table>
            <thead>
              <tr>
                <th>Work type</th>
                <th className="num">Hours</th>
                <th className="num">Cost</th>
                <th className="num">Entries</th>
              </tr>
            </thead>
            <tbody>
              {(workTypes.data ?? []).map((row) => (
                <tr key={String(row.key)}>
                  <td>{row.label}</td>
                  <td className="num">{fmtHours(row.hours)}</td>
                  <td className="num">{fmtMoney(row.cost)}</td>
                  <td className="num">{row.entry_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Panel>
        <Panel title="Effort mix by sub work type">
          <table>
            <thead>
              <tr>
                <th>Sub work type</th>
                <th className="num">Hours</th>
                <th className="num">Cost</th>
                <th className="num">Entries</th>
              </tr>
            </thead>
            <tbody>
              {(subWorkTypes.data ?? []).map((row) => (
                <tr key={String(row.key)}>
                  <td>{row.label}</td>
                  <td className="num">{fmtHours(row.hours)}</td>
                  <td className="num">{fmtMoney(row.cost)}</td>
                  <td className="num">{row.entry_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Panel>
      </div>

      <Panel title="Unrated hours (rate card gaps)" note="These hours are excluded from actual cost until a rate exists.">
        {unrated.data && unrated.data.length === 0 ? (
          <div className="muted small">Every costed hour has a rate.</div>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Employee</th>
                <th>Project</th>
                <th className="num">Hours</th>
                <th className="num">Entries</th>
              </tr>
            </thead>
            <tbody>
              {(unrated.data ?? []).map((row) => (
                <tr key={`${row.employee_id}-${row.project_id}`}>
                  <td>{row.full_name}</td>
                  <td>
                    {row.project_id ? (
                      <Link to={`/projects/${row.project_id}${search}`}>{row.project_name}</Link>
                    ) : (
                      <span className="muted">—</span>
                    )}
                  </td>
                  <td className="num">{fmtHours(row.hours)}</td>
                  <td className="num">{row.entry_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Panel>
    </>
  )
}
