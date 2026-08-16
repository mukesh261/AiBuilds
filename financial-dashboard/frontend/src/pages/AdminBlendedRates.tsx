import { useState } from 'react'

import { ErrorBox, Loading, Panel } from '../components/ui'
import { api } from '../lib/api'
import { fmtDate, fmtMoney } from '../lib/format'
import { AppSettings, BlendedRate, BulkImportResult } from '../lib/types'
import { useApi } from '../lib/useApi'

export default function AdminBlendedRates() {
  const rates = useApi<BlendedRate[]>('/api/blended-rates')
  const settings = useApi<AppSettings>('/api/settings')
  const [error, setError] = useState<string | null>(null)
  const [message, setMessage] = useState<string | null>(null)
  const [form, setForm] = useState({ role_key: '', location_key: '', cost_rate: '', effective_from: '', notes: '' })
  const [bulkFile, setBulkFile] = useState<File | null>(null)

  async function create() {
    setError(null)
    setMessage(null)
    try {
      await api.post('/api/blended-rates', {
        role_key: form.role_key,
        location_key: form.location_key,
        cost_rate: form.cost_rate,
        effective_from: form.effective_from,
        notes: form.notes || null,
      })
      setForm({ role_key: '', location_key: '', cost_rate: '', effective_from: '', notes: '' })
      setMessage('Blended rate saved and time entries re-costed.')
      rates.reload()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  async function remove(id: number) {
    setError(null)
    try {
      await api.del(`/api/blended-rates/${id}`)
      setMessage('Blended rate deleted and time entries re-costed.')
      rates.reload()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  async function bulkUpload() {
    if (!bulkFile) return
    setError(null)
    setMessage(null)
    try {
      const result = await api.upload<BulkImportResult>('/api/blended-rates/bulk-import', bulkFile)
      setMessage(
        `Bulk blended rates: ${result.created} created, ${result.updated} updated, ${result.skipped} skipped.` +
          (result.errors.length ? ` Problems: ${result.errors.join('; ')}` : ''),
      )
      rates.reload()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  const roleColumns = settings.data?.role_source_columns.join(' + ') ?? '—'

  return (
    <>
      <div className="page-head">
        <div>
          <h2>Blended role × location rates</h2>
          <div className="sub">
            Fallback used when an employee has no individual rate. Role key is built from {roleColumns}; location key from{' '}
            {settings.data?.location_source_column ?? '—'} (change under Settings).
          </div>
        </div>
      </div>

      <ErrorBox message={error ?? rates.error} />
      {message ? <div className="success">{message}</div> : null}

      <Panel title="Add blended rate">
        <div className="row">
          <div className="field">
            <label className="small muted">Role key</label>
            <input
              value={form.role_key}
              onChange={(event) => setForm({ ...form, role_key: event.currentTarget.value })}
              placeholder="Employee | Full Time"
            />
          </div>
          <div className="field">
            <label className="small muted">Location key</label>
            <input
              value={form.location_key}
              onChange={(event) => setForm({ ...form, location_key: event.currentTarget.value })}
              placeholder="EMEA"
            />
          </div>
          <div className="field">
            <label className="small muted">Cost rate / hour</label>
            <input value={form.cost_rate} onChange={(event) => setForm({ ...form, cost_rate: event.currentTarget.value })} />
          </div>
          <div className="field">
            <label className="small muted">Effective from</label>
            <input
              type="date"
              value={form.effective_from}
              onChange={(event) => setForm({ ...form, effective_from: event.currentTarget.value })}
            />
          </div>
          <button
            className="primary"
            onClick={create}
            disabled={!form.role_key || !form.location_key || !form.cost_rate || !form.effective_from}
          >
            Add
          </button>
        </div>
      </Panel>

      <Panel title="Bulk upload" note="Excel columns: Role key, Location key, Cost rate, Effective from, Notes (optional).">
        <div className="row">
          <input type="file" accept=".xlsx,.xlsm" onChange={(event) => setBulkFile(event.currentTarget.files?.[0] ?? null)} />
          <button onClick={bulkUpload} disabled={!bulkFile}>
            Upload
          </button>
        </div>
      </Panel>

      <Panel title="Blended rates">
        <Loading loading={rates.loading} />
        <table>
          <thead>
            <tr>
              <th>Role key</th>
              <th>Location</th>
              <th className="num">Rate</th>
              <th>Effective from</th>
              <th>Effective to</th>
              <th>Source</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {(rates.data ?? []).map((rate) => (
              <tr key={rate.id}>
                <td>{rate.role_key}</td>
                <td>{rate.location_key}</td>
                <td className="num">{fmtMoney(rate.cost_rate, true)}</td>
                <td>{fmtDate(rate.effective_from)}</td>
                <td>{rate.effective_to ? fmtDate(rate.effective_to) : 'open'}</td>
                <td>{rate.source ?? '—'}</td>
                <td>
                  <button className="danger" onClick={() => remove(rate.id)}>
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Panel>
    </>
  )
}
