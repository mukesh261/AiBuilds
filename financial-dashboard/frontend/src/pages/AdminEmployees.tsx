import { useState } from 'react'

import { ErrorBox, Loading, Panel } from '../components/ui'
import { api } from '../lib/api'
import { fmtDate, fmtMoney } from '../lib/format'
import { BulkImportResult, Employee } from '../lib/types'
import { useApi } from '../lib/useApi'

export default function AdminEmployees() {
  const employees = useApi<Employee[]>('/api/employees')
  const [error, setError] = useState<string | null>(null)
  const [message, setMessage] = useState<string | null>(null)
  const [openId, setOpenId] = useState<number | null>(null)
  const [form, setForm] = useState({ cost_rate: '', effective_from: '', notes: '' })
  const [bulkFile, setBulkFile] = useState<File | null>(null)

  async function addRate(employeeId: number) {
    setError(null)
    setMessage(null)
    try {
      await api.post(`/api/employees/${employeeId}/rates`, {
        cost_rate: form.cost_rate,
        effective_from: form.effective_from,
        notes: form.notes || null,
      })
      setForm({ cost_rate: '', effective_from: '', notes: '' })
      setMessage('Rate saved and time entries re-costed.')
      employees.reload()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  async function removeRate(rateId: number) {
    setError(null)
    try {
      await api.del(`/api/employee-rates/${rateId}`)
      setMessage('Rate deleted and time entries re-costed.')
      employees.reload()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  async function bulkUpload() {
    if (!bulkFile) return
    setError(null)
    setMessage(null)
    try {
      const result = await api.upload<BulkImportResult>('/api/employee-rates/bulk-import', bulkFile)
      setMessage(
        `Bulk rates: ${result.created} created, ${result.updated} updated, ${result.skipped} skipped.` +
          (result.errors.length ? ` Problems: ${result.errors.join('; ')}` : ''),
      )
      employees.reload()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  return (
    <>
      <div className="page-head">
        <div>
          <h2>Employees &amp; rate card</h2>
          <div className="sub">
            Employee cost rates are effective-dated: a time entry uses the rate that was effective on its entry date.
          </div>
        </div>
      </div>

      <ErrorBox message={error} />
      {message ? <div className="success">{message}</div> : null}

      <Panel
        title="Bulk rate upload"
        note="Excel columns: Full name, Cost rate, Effective from, Notes (optional)."
      >
        <div className="row">
          <input type="file" accept=".xlsx,.xlsm" onChange={(event) => setBulkFile(event.currentTarget.files?.[0] ?? null)} />
          <button onClick={bulkUpload} disabled={!bulkFile}>
            Upload rates
          </button>
        </div>
      </Panel>

      <Panel title="Employees" note="Attributes shown are the latest values seen in imported time entries.">
        <Loading loading={employees.loading} />
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Employee</th>
                <th>Emp type</th>
                <th>Employment</th>
                <th>Team</th>
                <th>Region</th>
                <th>Manager</th>
                <th className="num">Rates</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {(employees.data ?? []).map((employee) => (
                <tr key={employee.id}>
                  <td>{employee.full_name}</td>
                  <td>{employee.current_emp_type ?? '—'}</td>
                  <td>{employee.current_employment_type ?? '—'}</td>
                  <td>{employee.current_team ?? '—'}</td>
                  <td>{employee.current_region ?? '—'}</td>
                  <td>{employee.current_manager ?? '—'}</td>
                  <td className="num">
                    {employee.rates.length === 0 ? <span className="badge over_budget">none</span> : employee.rates.length}
                  </td>
                  <td>
                    <button onClick={() => setOpenId(openId === employee.id ? null : employee.id)}>
                      {openId === employee.id ? 'Hide' : 'Rates'}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {openId !== null
          ? (employees.data ?? [])
              .filter((employee) => employee.id === openId)
              .map((employee) => (
                <div key={employee.id} style={{ marginTop: 14 }}>
                  <h3 style={{ fontSize: 13 }}>{employee.full_name} — rate history</h3>
                  <table>
                    <thead>
                      <tr>
                        <th className="num">Rate</th>
                        <th>Effective from</th>
                        <th>Effective to</th>
                        <th>Source</th>
                        <th>Notes</th>
                        <th />
                      </tr>
                    </thead>
                    <tbody>
                      {employee.rates.map((rate) => (
                        <tr key={rate.id}>
                          <td className="num">{fmtMoney(rate.cost_rate, true)}</td>
                          <td>{fmtDate(rate.effective_from)}</td>
                          <td>{rate.effective_to ? fmtDate(rate.effective_to) : 'open'}</td>
                          <td>{rate.source ?? '—'}</td>
                          <td>{rate.notes ?? '—'}</td>
                          <td>
                            <button className="danger" onClick={() => removeRate(rate.id)}>
                              Delete
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  <div className="row" style={{ marginTop: 10 }}>
                    <div className="field">
                      <label className="small muted">Cost rate / hour</label>
                      <input
                        value={form.cost_rate}
                        onChange={(event) => setForm({ ...form, cost_rate: event.currentTarget.value })}
                        placeholder="95.00"
                      />
                    </div>
                    <div className="field">
                      <label className="small muted">Effective from</label>
                      <input
                        type="date"
                        value={form.effective_from}
                        onChange={(event) => setForm({ ...form, effective_from: event.currentTarget.value })}
                      />
                    </div>
                    <div className="field">
                      <label className="small muted">Notes</label>
                      <input value={form.notes} onChange={(event) => setForm({ ...form, notes: event.currentTarget.value })} />
                    </div>
                    <button
                      className="primary"
                      onClick={() => addRate(employee.id)}
                      disabled={!form.cost_rate || !form.effective_from}
                    >
                      Add rate
                    </button>
                  </div>
                  <div className="panel-note" style={{ marginTop: 6 }}>
                    Adding a rate closes the previous open-ended rate the day before this effective date.
                  </div>
                </div>
              ))
          : null}
      </Panel>
    </>
  )
}
