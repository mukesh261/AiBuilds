import { useState } from 'react'

import { ErrorBox, Loading, Panel } from '../components/ui'
import { api } from '../lib/api'
import { Program, Project } from '../lib/types'
import { useApi } from '../lib/useApi'

export default function AdminPrograms() {
  const programs = useApi<Program[]>('/api/programs')
  const projects = useApi<Project[]>('/api/projects')
  const [draft, setDraft] = useState({ name: '', description: '' })
  const [error, setError] = useState<string | null>(null)
  const [message, setMessage] = useState<string | null>(null)
  const [assign, setAssign] = useState<Record<number, string>>({})

  async function create() {
    setError(null)
    setMessage(null)
    try {
      await api.post('/api/programs', { name: draft.name, description: draft.description || null })
      setDraft({ name: '', description: '' })
      setMessage('Program created.')
      programs.reload()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  async function remove(id: number) {
    setError(null)
    try {
      await api.del(`/api/programs/${id}`)
      setMessage('Program deleted; its projects are now unassigned.')
      programs.reload()
      projects.reload()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  async function addProject(programId: number) {
    const projectId = assign[programId]
    if (!projectId) return
    setError(null)
    setMessage(null)
    try {
      await api.post(`/api/programs/${programId}/projects`, { project_ids: [Number(projectId)] })
      setAssign({ ...assign, [programId]: '' })
      setMessage('Project assigned to program.')
      programs.reload()
      projects.reload()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  async function unassign(projectId: number) {
    setError(null)
    try {
      await api.patch(`/api/projects/${projectId}`, { program_id: null })
      setMessage('Project removed from program.')
      programs.reload()
      projects.reload()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  const unassigned = (projects.data ?? []).filter((project) => project.program_id === null)

  return (
    <>
      <div className="page-head">
        <div>
          <h2>Programs</h2>
          <div className="sub">
            Programs are managed here by hand. A project belongs to at most one program; Application/service name is a
            separate tag and never drives the rollup.
          </div>
        </div>
      </div>

      <ErrorBox message={error ?? programs.error} />
      {message ? <div className="success">{message}</div> : null}

      <Panel title="Add program">
        <div className="row">
          <div className="field">
            <label className="small muted">Name</label>
            <input value={draft.name} onChange={(event) => setDraft({ ...draft, name: event.currentTarget.value })} />
          </div>
          <div className="field">
            <label className="small muted">Description</label>
            <input
              value={draft.description}
              onChange={(event) => setDraft({ ...draft, description: event.currentTarget.value })}
            />
          </div>
          <button className="primary" onClick={create} disabled={!draft.name}>
            Create
          </button>
        </div>
      </Panel>

      <Loading loading={programs.loading} />
      {(programs.data ?? []).map((program) => (
        <Panel
          key={program.id}
          title={program.name}
          note={program.description}
          action={
            <button className="danger" onClick={() => remove(program.id)}>
              Delete program
            </button>
          }
        >
          <table>
            <thead>
              <tr>
                <th>Project</th>
                <th>Status</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {program.projects.map((project) => (
                <tr key={project.id}>
                  <td>{project.name}</td>
                  <td>{project.status}</td>
                  <td>
                    <button onClick={() => unassign(project.id)}>Remove from program</button>
                  </td>
                </tr>
              ))}
              {program.projects.length === 0 ? (
                <tr>
                  <td colSpan={3} className="muted small">
                    No projects assigned yet.
                  </td>
                </tr>
              ) : null}
            </tbody>
          </table>
          <div className="row" style={{ marginTop: 10 }}>
            <select
              value={assign[program.id] ?? ''}
              onChange={(event) => setAssign({ ...assign, [program.id]: event.currentTarget.value })}
            >
              <option value="">Select an unassigned project…</option>
              {unassigned.map((project) => (
                <option key={project.id} value={project.id}>
                  {project.name}
                </option>
              ))}
            </select>
            <button onClick={() => addProject(program.id)} disabled={!assign[program.id]}>
              Assign
            </button>
          </div>
        </Panel>
      ))}
    </>
  )
}
