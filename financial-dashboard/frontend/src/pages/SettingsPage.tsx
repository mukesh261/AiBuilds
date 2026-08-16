import { useEffect, useState } from 'react'

import { ErrorBox, Loading, Panel } from '../components/ui'
import { api } from '../lib/api'
import { AppSettings } from '../lib/types'
import { useApi } from '../lib/useApi'

export default function SettingsPage() {
  const settings = useApi<AppSettings>('/api/settings')
  const choices = useApi<string[]>('/api/settings/dimension-choices')
  const [draft, setDraft] = useState<AppSettings | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [message, setMessage] = useState<string | null>(null)

  useEffect(() => {
    if (settings.data) setDraft(settings.data)
  }, [settings.data])

  async function save() {
    if (!draft) return
    setError(null)
    setMessage(null)
    try {
      await api.patch('/api/settings', {
        at_risk_burn_delta_pct: draft.at_risk_burn_delta_pct,
        over_budget_pct: draft.over_budget_pct,
        projection_window_weeks: draft.projection_window_weeks,
        leave_work_types: draft.leave_work_types,
        role_source_columns: draft.role_source_columns,
        location_source_column: draft.location_source_column,
      })
      setMessage('Settings saved and time entries re-costed where needed.')
      settings.reload()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  return (
    <>
      <div className="page-head">
        <div>
          <h2>Settings</h2>
          <div className="sub">Status thresholds, projection window, leave classification, and rate dimensions.</div>
        </div>
      </div>

      <ErrorBox message={error ?? settings.error} />
      {message ? <div className="success">{message}</div> : null}
      <Loading loading={settings.loading} />

      {draft ? (
        <>
          <Panel title="Status thresholds" note="At risk when burn % exceeds elapsed % by more than the delta.">
            <div className="row">
              <div className="field">
                <label className="small muted">At-risk burn delta (pp)</label>
                <input
                  value={draft.at_risk_burn_delta_pct}
                  onChange={(event) => setDraft({ ...draft, at_risk_burn_delta_pct: event.currentTarget.value })}
                />
              </div>
              <div className="field">
                <label className="small muted">Over-budget threshold (%)</label>
                <input
                  value={draft.over_budget_pct}
                  onChange={(event) => setDraft({ ...draft, over_budget_pct: event.currentTarget.value })}
                />
              </div>
              <div className="field">
                <label className="small muted">Projection window (weeks)</label>
                <input
                  type="number"
                  value={draft.projection_window_weeks}
                  onChange={(event) =>
                    setDraft({ ...draft, projection_window_weeks: Number(event.currentTarget.value) })
                  }
                />
              </div>
            </div>
          </Panel>

          <Panel
            title="Leave / overhead classification"
            note="Rows with a Leave type, or whose Work Type matches this list, are imported and reported but excluded from project cost."
          >
            <textarea
              rows={4}
              style={{ width: '100%' }}
              value={draft.leave_work_types.join('\n')}
              onChange={(event) =>
                setDraft({
                  ...draft,
                  leave_work_types: event.currentTarget.value
                    .split('\n')
                    .map((value) => value.trim())
                    .filter(Boolean),
                })
              }
            />
            <div className="panel-note">One work type per line.</div>
          </Panel>

          <Panel
            title="Blended rate dimensions"
            note="Role key is the joined value of the selected columns; location key is a single column."
          >
            <div className="row">
              <div className="field">
                <label className="small muted">Role source columns</label>
                <select
                  multiple
                  value={draft.role_source_columns}
                  onChange={(event) =>
                    setDraft({
                      ...draft,
                      role_source_columns: Array.from(event.currentTarget.selectedOptions).map((option) => option.value),
                    })
                  }
                >
                  {(choices.data ?? []).map((choice) => (
                    <option key={choice} value={choice}>
                      {choice}
                    </option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label className="small muted">Location source column</label>
                <select
                  value={draft.location_source_column}
                  onChange={(event) => setDraft({ ...draft, location_source_column: event.currentTarget.value })}
                >
                  {(choices.data ?? []).map((choice) => (
                    <option key={choice} value={choice}>
                      {choice}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            <div className="panel-note" style={{ marginTop: 6 }}>
              Changing these re-derives blended rate lookups; existing blended rate keys may need to be re-entered to match.
            </div>
          </Panel>

          <button className="primary" onClick={save}>
            Save settings
          </button>
        </>
      ) : null}
    </>
  )
}
