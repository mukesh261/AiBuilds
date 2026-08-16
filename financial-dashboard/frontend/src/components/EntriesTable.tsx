import { useState } from 'react'
import { Link } from 'react-router-dom'

import { fmtDate, fmtHours, fmtMoney } from '../lib/format'
import { TimeEntryPage, TimeEntryRow } from '../lib/types'
import { useApi } from '../lib/useApi'
import { Drawer, ErrorBox, Loading } from './ui'

/** Bottom-up drill: one entry -> employee, project, program. */
function EntryRollup({ entryId, onClose, filterSearch }: { entryId: number; onClose: () => void; filterSearch: string }) {
  interface Rollup {
    entry: Record<string, unknown>
    employee: { id: number; full_name: string } | null
    project: { project_id: number; project_name: string } | null
    program: { id: number; name: string } | null
  }
  const { data, loading, error } = useApi<Rollup>(`/api/dashboard/time-entries/${entryId}/rollup`)
  return (
    <Drawer title={`Time entry #${entryId} rollup`} onClose={onClose}>
      <ErrorBox message={error} />
      <Loading loading={loading} />
      {data ? (
        <>
          <p className="small muted">Where this entry rolls up to:</p>
          <p>
            Entry #{entryId}
            {data.employee ? <> — {data.employee.full_name}</> : null}
            {data.project ? (
              <>
                {' '}
                → <Link to={`/projects/${data.project.project_id}${filterSearch}`}>{data.project.project_name}</Link>
              </>
            ) : (
              <> → no project (leave/overhead)</>
            )}
            {data.program ? (
              <>
                {' '}
                → <Link to={`/programs/${data.program.id}${filterSearch}`}>{data.program.name}</Link>
              </>
            ) : (
              <> → no program</>
            )}
          </p>
          <table>
            <tbody>
              {Object.entries(data.entry).map(([key, value]) => (
                <tr key={key}>
                  <th>{key}</th>
                  <td>{value === null || value === undefined ? '—' : String(value)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      ) : null}
    </Drawer>
  )
}

export function EntriesTable({
  path,
  filterSearch,
  emptyMessage = 'No time entries match the current filters.',
}: {
  path: string
  filterSearch: string
  emptyMessage?: string
}) {
  const { data, loading, error } = useApi<TimeEntryPage>(path)
  const [selected, setSelected] = useState<number | null>(null)

  return (
    <>
      <ErrorBox message={error} />
      <Loading loading={loading} />
      {data && data.items.length === 0 ? <div className="muted small">{emptyMessage}</div> : null}
      {data && data.items.length > 0 ? (
        <>
          <div className="small muted" style={{ marginBottom: 6 }}>
            Showing {data.items.length} of {data.total} entries
          </div>
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Employee</th>
                  <th>Project</th>
                  <th>Task</th>
                  <th>Work type</th>
                  <th className="num">Hours</th>
                  <th className="num">Rate</th>
                  <th className="num">Cost</th>
                  <th>Rate source</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {data.items.map((entry: TimeEntryRow) => (
                  <tr key={entry.id}>
                    <td>{fmtDate(entry.entry_date)}</td>
                    <td>{entry.employee_name}</td>
                    <td>
                      {entry.project_id ? (
                        <Link to={`/projects/${entry.project_id}${filterSearch}`}>{entry.project_name}</Link>
                      ) : (
                        <span className="muted">{entry.leave_type ?? 'Non-project'}</span>
                      )}
                    </td>
                    <td>{entry.task_name ?? '—'}</td>
                    <td>{entry.work_type ?? '—'}</td>
                    <td className="num">{fmtHours(entry.hours)}</td>
                    <td className="num">{entry.cost_rate ? fmtMoney(entry.cost_rate, true) : '—'}</td>
                    <td className="num">{entry.cost_amount ? fmtMoney(entry.cost_amount, true) : '—'}</td>
                    <td>
                      <span className={`badge ${entry.rate_source === 'unrated' ? 'over_budget' : 'neutral'}`}>
                        {entry.rate_source}
                      </span>
                    </td>
                    <td>
                      <button onClick={() => setSelected(entry.id)}>Rollup</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      ) : null}
      {selected !== null ? (
        <EntryRollup entryId={selected} filterSearch={filterSearch} onClose={() => setSelected(null)} />
      ) : null}
    </>
  )
}
