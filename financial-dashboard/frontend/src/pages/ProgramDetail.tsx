import { useLocation, useParams, Link } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

import { EntriesTable } from '../components/EntriesTable'
import { FilterBar } from '../components/FilterBar'
import { Breadcrumbs, BurnBar, ErrorBox, HealthBadge, Kpi, Loading, Panel } from '../components/ui'
import { downloadFile } from '../lib/api'
import { filterSearch, withFilters } from '../lib/filters'
import { fmtHours, fmtMoney, fmtPct, num } from '../lib/format'
import { ProgramSummary } from '../lib/types'
import { useApi } from '../lib/useApi'
import { useState } from 'react'

export default function ProgramDetail() {
  const { programId } = useParams()
  const location = useLocation()
  const params = new URLSearchParams(location.search)
  const search = filterSearch(params)
  const program = useApi<ProgramSummary>(withFilters(`/api/dashboard/programs/${programId}`, params))
  const [exportError, setExportError] = useState<string | null>(null)

  const chartData = (program.data?.projects ?? []).map((project) => ({
    name: project.project_name,
    budget: num(project.approved_budget) ?? 0,
    actual: num(project.actual_cost) ?? 0,
    projected: num(project.projected_cost_at_completion) ?? 0,
  }))

  async function download(fmt: 'xlsx' | 'pdf') {
    setExportError(null)
    try {
      await downloadFile(withFilters(`/api/exports/programs/${programId}?fmt=${fmt}`, params), `program-${programId}.${fmt}`)
    } catch (err) {
      setExportError((err as Error).message)
    }
  }

  return (
    <>
      <Breadcrumbs
        items={[
          { label: 'Portfolio', to: `/${search}` },
          { label: 'Programs', to: `/programs${search}` },
          { label: program.data?.program_name ?? `Program ${programId}` },
        ]}
      />
      <div className="page-head">
        <div>
          <h2>{program.data?.program_name ?? 'Program'}</h2>
          <div className="sub">{program.data?.description ?? 'Program rollup'}</div>
        </div>
        <div className="actions">
          <button onClick={() => download('xlsx')}>Export Excel</button>
          <button onClick={() => download('pdf')}>Export PDF</button>
        </div>
      </div>
      <FilterBar hiddenKeys={['program_ids']} />
      <ErrorBox message={program.error ?? exportError} />
      <Loading loading={program.loading} />

      {program.data ? (
        <>
          <div className="kpis">
            <Kpi label="Projects" value={program.data.project_count} />
            <Kpi label="Approved budget" value={fmtMoney(program.data.approved_budget)} />
            <Kpi label="Actual cost" value={fmtMoney(program.data.actual_cost)} />
            <Kpi label="Remaining" value={fmtMoney(program.data.remaining_budget)} />
            <Kpi label="Burn" value={fmtPct(program.data.burn_pct)} hint={`${fmtPct(program.data.elapsed_pct)} elapsed`} />
            <Kpi label="Projected" value={fmtMoney(program.data.projected_cost_at_completion)} />
            <Kpi label="Variance" value={fmtMoney(program.data.variance_amount)} hint={fmtPct(program.data.variance_pct)} />
            <Kpi label="Unrated hours" value={fmtHours(program.data.unrated_hours)} />
          </div>

          <Panel title="Program status" action={<HealthBadge health={program.data.health} />}>
            <BurnBar pct={program.data.burn_pct} />
          </Panel>

          <Panel title="Budget vs actual vs projected by project">
            <div className="chart">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="name" />
                  <YAxis />
                  <Tooltip formatter={(value: number) => fmtMoney(value)} />
                  <Legend />
                  <Bar dataKey="budget" name="Budget" fill="#98a2b3" />
                  <Bar dataKey="actual" name="Actual" fill="#1f4fd8" />
                  <Bar dataKey="projected" name="Projected" fill="#d99100" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Panel>

          <Panel title="Projects in this program" note="Drill into a project for its cost breakdown and entries.">
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Project</th>
                    <th>Status</th>
                    <th className="num">Budget</th>
                    <th className="num">Actual</th>
                    <th className="num">Remaining</th>
                    <th>Burn</th>
                    <th className="num">Projected</th>
                    <th className="num">Variance</th>
                    <th className="num">Hours</th>
                    <th>Health</th>
                  </tr>
                </thead>
                <tbody>
                  {program.data.projects.map((project) => (
                    <tr key={project.project_id}>
                      <td>
                        <Link to={`/projects/${project.project_id}${search}`}>{project.project_name}</Link>
                      </td>
                      <td>{project.status}</td>
                      <td className="num">{fmtMoney(project.approved_budget)}</td>
                      <td className="num">{fmtMoney(project.actual_cost)}</td>
                      <td className="num">{fmtMoney(project.remaining_budget)}</td>
                      <td>
                        <BurnBar pct={project.burn_pct} />
                      </td>
                      <td className="num">{fmtMoney(project.projected_cost_at_completion)}</td>
                      <td className="num">{fmtMoney(project.variance_amount)}</td>
                      <td className="num">{fmtHours(project.hours)}</td>
                      <td>
                        <HealthBadge health={project.health} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>

          <Panel title="Recent entries across the program">
            <EntriesTable
              path={withFilters(
                '/api/dashboard/time-entries?limit=50&include_leave=false',
                (() => {
                  const next = new URLSearchParams(params)
                  next.set('program_ids', String(programId))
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
