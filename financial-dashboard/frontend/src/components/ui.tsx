import { ReactNode } from 'react'
import { Link } from 'react-router-dom'

import { HEALTH_LABELS, fmtPct, num } from '../lib/format'

export function Kpi({ label, value, hint }: { label: string; value: ReactNode; hint?: ReactNode }) {
  return (
    <div className="kpi">
      <div className="label">{label}</div>
      <div className="value">{value}</div>
      {hint ? <div className="hint">{hint}</div> : null}
    </div>
  )
}

export function HealthBadge({ health }: { health: string }) {
  return <span className={`badge ${health}`}>{HEALTH_LABELS[health] ?? health}</span>
}

export function BurnBar({ pct }: { pct: string | number | null }) {
  const value = num(pct)
  if (value === null) return <span className="muted">—</span>
  const width = Math.max(0, Math.min(100, value))
  const cls = value >= 100 ? 'bar over' : value >= 85 ? 'bar risk' : 'bar'
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
      <div className={cls} title={`${fmtPct(pct)} of budget`}>
        <span style={{ width: `${width}%` }} />
      </div>
      <span className="small">{fmtPct(pct)}</span>
    </div>
  )
}

export function Panel({ title, action, children, note }: { title?: string; action?: ReactNode; children: ReactNode; note?: ReactNode }) {
  return (
    <div className="panel">
      {title || action ? (
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12 }}>
          {title ? <h3>{title}</h3> : <span />}
          {action}
        </div>
      ) : null}
      {note ? <div className="panel-note" style={{ marginBottom: 8 }}>{note}</div> : null}
      {children}
    </div>
  )
}

export function ErrorBox({ message }: { message: string | null }) {
  if (!message) return null
  return <div className="error">{message}</div>
}

export function Loading({ loading }: { loading: boolean }) {
  if (!loading) return null
  return <div className="muted small">Loading…</div>
}

export interface Crumb {
  label: string
  to?: string
}

/** Path indicator for drill-down; links already carry the active filter query. */
export function Breadcrumbs({ items }: { items: Crumb[] }) {
  return (
    <div className="breadcrumbs">
      {items.map((item, index) => (
        <span key={`${item.label}-${index}`}>
          {index > 0 ? <span style={{ marginRight: 6 }}>/</span> : null}
          {item.to ? <Link to={item.to}>{item.label}</Link> : <span>{item.label}</span>}
        </span>
      ))}
    </div>
  )
}

export function Drawer({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  return (
    <div className="drawer" onClick={onClose}>
      <div className="drawer-body" onClick={(event) => event.stopPropagation()}>
        <div className="drawer-head">
          <h3 style={{ margin: 0 }}>{title}</h3>
          <button onClick={onClose}>Close</button>
        </div>
        {children}
      </div>
    </div>
  )
}
