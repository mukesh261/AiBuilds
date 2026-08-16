const money = new Intl.NumberFormat('en-US', {
  style: 'currency',
  currency: 'USD',
  maximumFractionDigits: 0,
})

const moneyPrecise = new Intl.NumberFormat('en-US', {
  style: 'currency',
  currency: 'USD',
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})

const number = new Intl.NumberFormat('en-US', { maximumFractionDigits: 1 })

export function num(value: string | number | null | undefined): number | null {
  if (value === null || value === undefined || value === '') return null
  const parsed = typeof value === 'number' ? value : Number(value)
  return Number.isFinite(parsed) ? parsed : null
}

export function fmtMoney(value: string | number | null | undefined, precise = false): string {
  const parsed = num(value)
  if (parsed === null) return '—'
  return precise ? moneyPrecise.format(parsed) : money.format(parsed)
}

export function fmtHours(value: string | number | null | undefined): string {
  const parsed = num(value)
  return parsed === null ? '—' : `${number.format(parsed)} h`
}

export function fmtPct(value: string | number | null | undefined): string {
  const parsed = num(value)
  return parsed === null ? '—' : `${number.format(parsed)}%`
}

export function fmtNumber(value: string | number | null | undefined): string {
  const parsed = num(value)
  return parsed === null ? '—' : number.format(parsed)
}

export function fmtDate(value: string | null | undefined): string {
  if (!value) return '—'
  return value.slice(0, 10)
}

export function fmtDateTime(value: string | null | undefined): string {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString()
}

export const HEALTH_LABELS: Record<string, string> = {
  on_track: 'On track',
  at_risk: 'At risk',
  over_budget: 'Over budget',
  no_budget: 'No budget',
}
