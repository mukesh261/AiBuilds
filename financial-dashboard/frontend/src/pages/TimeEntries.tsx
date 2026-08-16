import { useState } from 'react'
import { useLocation } from 'react-router-dom'

import { EntriesTable } from '../components/EntriesTable'
import { FilterBar } from '../components/FilterBar'
import { Panel } from '../components/ui'
import { filterSearch, withFilters } from '../lib/filters'

export default function TimeEntries() {
  const location = useLocation()
  const params = new URLSearchParams(location.search)
  const search = filterSearch(params)
  const [includeLeave, setIncludeLeave] = useState(true)
  const [limit, setLimit] = useState(100)

  return (
    <>
      <div className="page-head">
        <div>
          <h2>Time entries</h2>
          <div className="sub">The raw rows behind every number. Use Rollup to trace an entry up to its program.</div>
        </div>
      </div>
      <FilterBar />
      <Panel
        title="Entries"
        action={
          <div className="row">
            <label className="small">
              <input
                type="checkbox"
                checked={includeLeave}
                onChange={(event) => setIncludeLeave(event.currentTarget.checked)}
              />{' '}
              Include leave/overhead
            </label>
            <select value={limit} onChange={(event) => setLimit(Number(event.currentTarget.value))}>
              {[50, 100, 250, 500].map((value) => (
                <option key={value} value={value}>
                  {value} rows
                </option>
              ))}
            </select>
          </div>
        }
      >
        <EntriesTable
          path={withFilters(`/api/dashboard/time-entries?limit=${limit}&include_leave=${includeLeave}`, params)}
          filterSearch={search}
        />
      </Panel>
    </>
  )
}
