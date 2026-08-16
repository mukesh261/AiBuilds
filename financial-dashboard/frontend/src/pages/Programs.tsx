import { Link, useLocation } from 'react-router-dom'

import { FilterBar } from '../components/FilterBar'
import { BurnBar, ErrorBox, HealthBadge, Loading, Panel } from '../components/ui'
import { filterSearch, withFilters } from '../lib/filters'
import { fmtHours, fmtMoney, fmtPct } from '../lib/format'
import { ProgramSummary } from '../lib/types'
import { useApi } from '../lib/useApi'

export default function Programs() {
  const location = useLocation()
  const params = new URLSearchParams(location.search)
  const search = filterSearch(params)
  const programs = useApi<ProgramSummary[]>(withFilters('/api/dashboard/programs', params))

  return (
    <>
      <div className="page-head">
        <div>
          <h2>Program rollups</h2>
          <div className="sub">Several related projects rolled up into one Program view.</div>
        </div>
      </div>
      <FilterBar />
      <ErrorBox message={programs.error} />
      <Loading loading={programs.loading} />
      <Panel title="Programs">
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Program</th>
                <th className="num">Projects</th>
                <th className="num">Budget</th>
                <th className="num">Actual</th>
                <th className="num">Remaining</th>
                <th>Burn</th>
                <th className="num">Projected</th>
                <th className="num">Variance</th>
                <th className="num">Hours</th>
                <th className="num">Unrated</th>
                <th>Health</th>
              </tr>
            </thead>
            <tbody>
              {(programs.data ?? []).map((program) => (
                <tr key={program.program_id}>
                  <td>
                    <Link to={`/programs/${program.program_id}${search}`}>{program.program_name}</Link>
                  </td>
                  <td className="num">{program.project_count}</td>
                  <td className="num">{fmtMoney(program.approved_budget)}</td>
                  <td className="num">{fmtMoney(program.actual_cost)}</td>
                  <td className="num">{fmtMoney(program.remaining_budget)}</td>
                  <td>
                    <BurnBar pct={program.burn_pct} />
                  </td>
                  <td className="num">{fmtMoney(program.projected_cost_at_completion)}</td>
                  <td className="num">{fmtMoney(program.variance_amount)}</td>
                  <td className="num">{fmtHours(program.hours)}</td>
                  <td className="num">{fmtHours(program.unrated_hours)}</td>
                  <td>
                    <HealthBadge health={program.health} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {programs.data && programs.data.length === 0 ? (
          <div className="muted small">No programs yet — create one under Admin → Programs.</div>
        ) : null}
        <div className="panel-note" style={{ marginTop: 8 }}>
          Program burn % ignores projects without an approved budget. {fmtPct(null)} means no budget to compare against.
        </div>
      </Panel>
    </>
  )
}
