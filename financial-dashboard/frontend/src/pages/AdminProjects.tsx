import { useState } from 'react'

import { ErrorBox, Loading, Panel } from '../components/ui'
import { api } from '../lib/api'
import { fmtDate, fmtMoney } from '../lib/format'
import { Program, Project } from '../lib/types'
import { useApi } from '../lib/useApi'

const STATUSES = ['active', 'on_hold', 'closed']

interface Draft {
  name: string
  status: string
  start_date: string
  target_end_date: string
  approved_budget: string
  program_id: string
}

const EMPTY: Draft = { name: '', status: 'active', start_date: '', target_end_date: '', approved_budget: '', program_id: '' }

export default function AdminProjects() {
  const projects = useApi<Project[]>('/api/projects')
  const programs = useApi<Program[]>('/api/programs')
  const [draft, setDraft] = useState<Draft>(EMPTY)
  const [editing, setEditing] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [message, setMessage] = useState<string | null>(null)

  function payload(source: Draft) {
    return {
      name: source.name,
      status: source.status,
      start_date: source.start_date || null,
      target_end_date: source.target_end_date || null,
      approved_budget: source.approved_budget === '' ? null : source.approved_budget,
      program_id: source.program_id === '' ? null : Number(source.program_id),
    }
  }

  async function save() {
    setError(null)
    setMessage(null)
    try {
      if (editing === null) await api.post('/api/projects', payload(draft))
      else await api.patch(`/api/projects/${editing}`, payload(draft))
      setDraft(EMPTY)
      setEditing(null)
      setMessage('Project saved.')
      projects.reload()
      programs.reload()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  async function remove(id: number) {
    setError(null)
    try {
      await api.del(`/api/projects/${id}`)
      setMessage('Project deleted.')
      projects.reload()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  return (
    <>
      <div className="page-head">
        <div>
          <h2>Projects &amp; budgets</h2>
          <div className="sub">Approved budget, status and dates drive burn, runway and variance.</div>
        </div>
      </div>

      <ErrorBox message={error ?? projects.error} />
      {message ? <div className="success">{message}</div> : null}

      <Panel title={editing === null ? 'Add project' : `Edit project #${editing}`}>
        <div className="row">
          <div className="field">
            <label className="small muted">Name</label>
            <input value={draft.name} onChange={(event) => setDraft({ ...draft, name: event.currentTarget.value })} />
          </div>
          <div className="field">
            <label className="small muted">Status</label>
            <select value={draft.status} onChange={(event) => setDraft({ ...draft, status: event.currentTarget.value })}>
              {STATUSES.map((status) => (
                <option key={status} value={status}>
                  {status}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label className="small muted">Start date</label>
            <input
              type="date"
              value={draft.start_date}
              onChange={(event) => setDraft({ ...draft, start_date: event.currentTarget.value })}
            />
          </div>
          <div className="field">
            <label className="small muted">Target end date</label>
            <input
              type="date"
              value={draft.target_end_date}
              onChange={(event) => setDraft({ ...draft, target_end_date: event.currentTarget.value })}
            />
          </div>
          <div className="field">
            <label className="small muted">Approved budget</label>
            <input
              value={draft.approved_budget}
              onChange={(event) => setDraft({ ...draft, approved_budget: event.currentTarget.value })}
              placeholder="250000"
            />
          </div>
          <div className="field">
            <label className="small muted">Program</label>
            <select value={draft.program_id} onChange={(event) => setDraft({ ...draft, program_id: event.currentTarget.value })}>
              <option value="">(none)</option>
              {(programs.data ?? []).map((program) => (
                <option key={program.id} value={program.id}>
                  {program.name}
                </option>
              ))}
            </select>
          </div>
          <button className="primary" onClick={save} disabled={!draft.name}>
            {editing === null ? 'Create' : 'Save'}
          </button>
          {editing !== null ? (
            <button
              onClick={() => {
                setEditing(null)
                setDraft(EMPTY)
              }}
            >
              Cancel
            </button>
          ) : null}
        </div>
      </Panel>

      <Panel title="Projects">
        <Loading loading={projects.loading} />
        <table>
          <thead>
            <tr>
              <th>Project</th>
              <th>Status</th>
              <th>Start</th>
              <th>Target end</th>
              <th className="num">Approved budget</th>
              <th>Program</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {(projects.data ?? []).map((project) => (
              <tr key={project.id}>
                <td>{project.name}</td>
                <td>{project.status}</td>
                <td>{fmtDate(project.start_date)}</td>
                <td>{fmtDate(project.target_end_date)}</td>
                <td className="num">
                  {project.approved_budget ? fmtMoney(project.approved_budget) : <span className="badge no_budget">none</span>}
                </td>
                <td>{(programs.data ?? []).find((program) => program.id === project.program_id)?.name ?? '—'}</td>
                <td>
                  <button
                    onClick={() => {
                      setEditing(project.id)
                      setDraft({
                        name: project.name,
                        status: project.status,
                        start_date: project.start_date ?? '',
                        target_end_date: project.target_end_date ?? '',
                        approved_budget: project.approved_budget ?? '',
                        program_id: project.program_id === null ? '' : String(project.program_id),
                      })
                    }}
                  >
                    Edit
                  </button>{' '}
                  <button className="danger" onClick={() => remove(project.id)}>
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="panel-note" style={{ marginTop: 8 }}>
          Deleting a project is blocked while time entries still reference it.
        </div>
      </Panel>
    </>
  )
}
