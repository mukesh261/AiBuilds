import { useState } from 'react'

import { ErrorBox, Loading, Panel } from '../components/ui'
import { api } from '../lib/api'
import { fmtDate, fmtDateTime } from '../lib/format'
import { ImportBatch, ImportPreview } from '../lib/types'
import { useApi } from '../lib/useApi'

export default function ImportPage() {
  const history = useApi<ImportBatch[]>('/api/imports')
  const [file, setFile] = useState<File | null>(null)
  const [preview, setPreview] = useState<ImportPreview | null>(null)
  const [mapping, setMapping] = useState<Record<string, string>>({})
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<ImportBatch | null>(null)
  const [openBatch, setOpenBatch] = useState<number | null>(null)
  const batchDetail = useApi<ImportBatch>(openBatch === null ? null : `/api/imports/${openBatch}`)

  async function upload() {
    if (!file) return
    setBusy(true)
    setError(null)
    setResult(null)
    try {
      const data = await api.upload<ImportPreview>('/api/imports/preview', file)
      setPreview(data)
      setMapping(data.suggested_mapping)
    } catch (err) {
      setError((err as Error).message)
      setPreview(null)
    } finally {
      setBusy(false)
    }
  }

  async function commit() {
    if (!preview) return
    setBusy(true)
    setError(null)
    try {
      const batch = await api.post<ImportBatch>('/api/imports/commit', {
        staging_id: preview.staging_id,
        mapping,
      })
      setResult(batch)
      setPreview(null)
      setFile(null)
      history.reload()
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  const missingRequired = preview
    ? preview.required_fields.filter((field) => !Object.values(mapping).includes(field))
    : []

  return (
    <>
      <div className="page-head">
        <div>
          <h2>Import ClickTime export</h2>
          <div className="sub">
            Upload an .xlsx export, confirm the column mapping, review flagged rows, then import. Re-importing the same
            period updates the matching rows instead of duplicating them.
          </div>
        </div>
      </div>

      <ErrorBox message={error} />

      <Panel title="1. Upload file">
        <div className="row">
          <input
            type="file"
            accept=".xlsx,.xlsm"
            onChange={(event) => {
              setFile(event.currentTarget.files?.[0] ?? null)
              setPreview(null)
              setResult(null)
            }}
          />
          <button className="primary" onClick={upload} disabled={!file || busy}>
            {busy && !preview ? 'Parsing…' : 'Parse & preview'}
          </button>
        </div>
        <div className="panel-note" style={{ marginTop: 6 }}>
          Synthetic sample files live in <code>sample-data/</code> in the repo.
        </div>
      </Panel>

      {result ? (
        <div className="success">
          Imported <strong>{result.file_name}</strong>: {result.rows_total} rows read, {result.rows_imported} new,{' '}
          {result.rows_updated} updated, {result.rows_excluded_leave} leave/overhead rows retained but excluded from project
          cost, {result.rows_flagged} flagged. Status: {result.status}.
        </div>
      ) : null}

      {preview ? (
        <>
          <Panel
            title="2. Confirm column mapping"
            note="Every source column can be mapped to a canonical field or ignored."
          >
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Source column</th>
                    <th>Maps to</th>
                    <th>First value</th>
                  </tr>
                </thead>
                <tbody>
                  {preview.headers.map((header) => (
                    <tr key={header}>
                      <td>{header}</td>
                      <td>
                        <select
                          value={mapping[header] ?? ''}
                          onChange={(event) =>
                            setMapping({ ...mapping, [header]: event.currentTarget.value })
                          }
                        >
                          <option value="">(ignore)</option>
                          {preview.canonical_fields.map((field) => (
                            <option key={field} value={field}>
                              {preview.field_labels[field] ?? field}
                              {preview.required_fields.includes(field) ? ' *' : ''}
                            </option>
                          ))}
                        </select>
                      </td>
                      <td className="muted small">{preview.sample_rows[0]?.[header] ?? '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {missingRequired.length > 0 ? (
              <div className="error" style={{ marginTop: 10 }}>
                Required fields not mapped: {missingRequired.join(', ')}
              </div>
            ) : null}
          </Panel>

          <Panel title="3. Validation">
            <div className="row" style={{ gap: 18 }}>
              <div>
                <div className="muted small">Rows read</div>
                <strong>{preview.row_count}</strong>
              </div>
              <div>
                <div className="muted small">Importable</div>
                <strong>{preview.valid_row_count}</strong>
              </div>
              <div>
                <div className="muted small">Flagged rows</div>
                <strong>{preview.error_row_count}</strong>
              </div>
              <div>
                <div className="muted small">Leave/overhead</div>
                <strong>{preview.leave_row_count}</strong>
              </div>
            </div>
            {preview.validation_preview.length > 0 ? (
              <div className="table-scroll" style={{ marginTop: 10 }}>
                <table>
                  <thead>
                    <tr>
                      <th>Row</th>
                      <th>Severity</th>
                      <th>Code</th>
                      <th>Problem</th>
                    </tr>
                  </thead>
                  <tbody>
                    {preview.validation_preview.map((issue, index) => (
                      <tr key={`${issue.row_number}-${index}`}>
                        <td>{issue.row_number}</td>
                        <td>
                          <span className={`badge ${issue.severity === 'error' ? 'over_budget' : 'at_risk'}`}>
                            {issue.severity}
                          </span>
                        </td>
                        <td>{issue.code}</td>
                        <td>{issue.message}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="muted small" style={{ marginTop: 8 }}>
                No problems found.
              </div>
            )}
            <div className="panel-note" style={{ marginTop: 8 }}>
              Flagged rows are recorded against the import instead of being silently dropped, and are not costed.
            </div>
          </Panel>

          <Panel title="4. Import">
            <div className="row">
              <button className="primary" onClick={commit} disabled={busy || missingRequired.length > 0}>
                {busy ? 'Importing…' : `Import ${preview.valid_row_count} rows`}
              </button>
              <button onClick={() => setPreview(null)} disabled={busy}>
                Cancel
              </button>
            </div>
          </Panel>
        </>
      ) : null}

      <Panel title="Import history">
        <Loading loading={history.loading} />
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>#</th>
                <th>File</th>
                <th>Uploaded</th>
                <th>By</th>
                <th>Period</th>
                <th className="num">Rows</th>
                <th className="num">New</th>
                <th className="num">Updated</th>
                <th className="num">Leave</th>
                <th className="num">Flagged</th>
                <th>Status</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {(history.data ?? []).map((batch) => (
                <tr key={batch.id}>
                  <td>{batch.id}</td>
                  <td>{batch.file_name}</td>
                  <td>{fmtDateTime(batch.uploaded_at)}</td>
                  <td>{batch.user?.email ?? '—'}</td>
                  <td>
                    {fmtDate(batch.period_start)} → {fmtDate(batch.period_end)}
                  </td>
                  <td className="num">{batch.rows_total}</td>
                  <td className="num">{batch.rows_imported}</td>
                  <td className="num">{batch.rows_updated}</td>
                  <td className="num">{batch.rows_excluded_leave}</td>
                  <td className="num">{batch.rows_flagged}</td>
                  <td>
                    <span className={`badge ${batch.status === 'completed' ? 'on_track' : 'at_risk'}`}>{batch.status}</span>
                  </td>
                  <td>
                    <button onClick={() => setOpenBatch(openBatch === batch.id ? null : batch.id)}>
                      {openBatch === batch.id ? 'Hide' : 'Flagged rows'}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {openBatch !== null ? (
          <div style={{ marginTop: 12 }}>
            <Loading loading={batchDetail.loading} />
            <ErrorBox message={batchDetail.error} />
            {batchDetail.data && (batchDetail.data.issues ?? []).length === 0 ? (
              <div className="muted small">No flagged rows for import #{openBatch}.</div>
            ) : null}
            {batchDetail.data && (batchDetail.data.issues ?? []).length > 0 ? (
              <table>
                <thead>
                  <tr>
                    <th>Row</th>
                    <th>Severity</th>
                    <th>Code</th>
                    <th>Problem</th>
                  </tr>
                </thead>
                <tbody>
                  {(batchDetail.data.issues ?? []).map((issue) => (
                    <tr key={issue.id}>
                      <td>{issue.row_number}</td>
                      <td>{issue.severity}</td>
                      <td>{issue.code}</td>
                      <td>{issue.message}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : null}
          </div>
        ) : null}
      </Panel>
    </>
  )
}
