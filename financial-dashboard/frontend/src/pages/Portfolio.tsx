import { Link, useLocation } from 'react-router-dom'

import { FilterBar } from '../components/FilterBar'
import { BurnBar, ErrorBox, HealthBadge, Kpi, Loading, Panel } from '../components/ui'
import { fmtDate, fmtHours, fmtMoney, fmtPct } from '../lib/format'
import { filterSearch, withFilters } from '../lib/filters'
import { Overview, ProjectSummary } from '../lib/types'
import { useApi } from '../lib/useApi'

export default function Portfolio() {
  const location = useLocation()
  const params = new URLSearchParams(location.search)
  const search = filterSearch(params)
  const overview = useApi<Overview>(withFilters('/api/dashboard/overview', params))
  const projects = useApi<ProjectSummary[]>(withFilters('/api/dashboard/projects', params))

  return (
    <>
      <div className="page-head">
        <div>
          <h2>Portfolio overview</h2>
          <div className="sub">
            Budget vs actual labour cost across all projects{overview.data ? ` — as of ${fmtDate(overview.data.as_of)}` : ''}
          </div>
        </div>
      </div>

      <FilterBar />
      <ErrorBox message={overview.error ?? projects.error} />
      <Loading loading={overview.loading} />

      {overview.data ? (
        <>
          <div className="kpis">
            <Kpi label="Projects" value={overview.data.project_count} />
            <Kpi label="Approved budget" value={fmtMoney(overview.data.total_budget)} />
            <Kpi
              label="Actual cost"
              value={fmtMoney(overview.data.total_actual_cost)}
              hint="Excludes leave/overhead and unrated hours"
            />
            <Kpi label="Logged hours" value={fmtHours(overview.data.total_hours)} />
            <Kpi
              label="Unrated hours"
              value={fmtHours(overview.data.unrated_hours)}
              hint={`${overview.data.unrated_entry_count} entries excluded from cost`}
            />
            <Kpi
              label="Needs attention"
              value={overview.data.needs_attention.length}
              hint={Object.entries(overview.data.status_counts)
                .map(([key, count]) => `${key.replace('_', ' ')}: ${count}`)
                .join(' · ')}
            />
          </div>

          <Panel title="Needs attention" note="Projects at risk, over budget, or missing a budget.">
            {overview.data.needs_attention.length === 0 && overview.data.projects_without_budget.length === 0 ? (
              <div className="muted small">Nothing needs attention with the current filters.</div>
            ) : (
              <>
                {overview.data.needs_attention.map((project) => (
                  <div key={project.project_id} style={{ marginBottom: 8 }}>
                    <HealthBadge health={project.health} />{' '}
                    <Link to={`/projects/${project.project_id}${search}`}>{project.project_name}</Link>{' '}
                    <span className="muted small">
                      {fmtMoney(project.actual_cost)} of {fmtMoney(project.approved_budget)} ({fmtPct(project.burn_pct)} burn,{' '}
                      {fmtPct(project.elapsed_pct)} of schedule elapsed) — projected {fmtMoney(project.projected_cost_at_completion)},
                      variance {fmtMoney(project.variance_amount)}
                    </span>
                  </div>
                ))}
                {overview.data.projects_without_budget.map((project) => (
                  <div key={`nb-${project.project_id}`} style={{ marginBottom: 8 }}>
                    <span className="badge no_budget">No budget</span>{' '}
                    <Link to={`/projects/${project.project_id}${search}`}>{project.project_name}</Link>{' '}
                    <span className="muted small">has cost but no approved budget</span>
                  </div>
                ))}
              </>
            )}
          </Panel>
        </>
      ) : null}

      <Panel title="Projects">
        <Loading loading={projects.loading} />
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Project</th>
                <th>Program</th>
                <th>Status</th>
                <th className="num">Budget</th>
                <th className="num">Actual</th>
                <th className="num">Remaining</th>
                <th>Burn</th>
                <th className="num">Elapsed</th>
                <th className="num">Projected</th>
                <th className="num">Variance</th>
                <th className="num">Hours</th>
                <th className="num">Unrated</th>
                <th>Health</th>
              </tr>
            </thead>
            <tbody>
              {(projects.data ?? []).map((project) => (
                <tr key={project.project_id}>
                  <td>
                    <Link to={`/projects/${project.project_id}${search}`}>{project.project_name}</Link>
                  </td>
                  <td>
                    {project.program_id ? (
                      <Link to={`/programs/${project.program_id}${search}`}>{project.program_name}</Link>
                    ) : (
                      <span className="muted">—</span>
                    )}
                  </td>
                  <td>{project.status}</td>
                  <td className="num">{fmtMoney(project.approved_budget)}</td>
                  <td className="num">{fmtMoney(project.actual_cost)}</td>
                  <td className="num">{fmtMoney(project.remaining_budget)}</td>
                  <td>
                    <BurnBar pct={project.burn_pct} />
                  </td>
                  <td className="num">{fmtPct(project.elapsed_pct)}</td>
                  <td className="num">{fmtMoney(project.projected_cost_at_completion)}</td>
                  <td className="num">{fmtMoney(project.variance_amount)}</td>
                  <td className="num">{fmtHours(project.hours)}</td>
                  <td className="num">{fmtHours(project.unrated_hours)}</td>
                  <td>
                    <HealthBadge health={project.health} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
    </>
  )
}
