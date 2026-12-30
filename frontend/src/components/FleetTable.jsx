import { useMemo, useState } from 'react'
import { DEMO_FLEET_ASSETS } from '../data/demoData.js'
import { formatNumber } from '../utils/formatters.js'
import { SearchIcon, SortIcon } from './Icons.jsx'
import StatusPill from './StatusPill.jsx'

const FILTER_OPTIONS = [
  { id: 'all', label: 'All' },
  { id: 'active', label: 'Active' },
  { id: 'second_life', label: 'Second-Life' },
  { id: 'below_eol', label: 'Below 80%' },
  { id: 'retired', label: 'Retired' },
]

const STATUS_DISPLAY = {
  active: { label: 'Active', tone: 'ok' },
  second_life: { label: 'Second-Life', tone: 'info' },
  retired: { label: 'Retired', tone: 'error' },
  archived: { label: 'Archived', tone: 'neutral' },
}

function sohBarColor(soh, threshold) {
  if (soh < threshold) return 'bg-rose-400'
  if (soh < threshold + 5) return 'bg-amber-400'
  return 'bg-emerald-400'
}

export default function FleetTable() {
  const [query, setQuery] = useState('')
  const [filter, setFilter] = useState('all')
  const [sortBy, setSortBy] = useState('soh')
  const [sortDir, setSortDir] = useState('asc')

  const toggleSort = (column) => {
    if (sortBy === column) {
      setSortDir((prev) => (prev === 'asc' ? 'desc' : 'asc'))
      return
    }
    setSortBy(column)
    setSortDir(column === 'soh' ? 'asc' : 'desc')
  }

  const rows = useMemo(() => {
    const normalized = query.trim().toLowerCase()
    const filtered = DEMO_FLEET_ASSETS.filter((asset) => {
      if (filter === 'below_eol' && asset.soh_observed_pct >= asset.eol_soh_threshold_pct) {
        return false
      }
      if (
        filter !== 'all' &&
        filter !== 'below_eol' &&
        asset.lifecycle_status !== filter
      ) {
        return false
      }
      if (!normalized) return true
      return (
        asset.battery_code.toLowerCase().includes(normalized) ||
        asset.model_name.toLowerCase().includes(normalized) ||
        asset.chemistry.toLowerCase().includes(normalized) ||
        asset.asset_level.toLowerCase().includes(normalized)
      )
    })

    const factor = sortDir === 'asc' ? 1 : -1
    return [...filtered].sort((a, b) => {
      if (sortBy === 'cycles') return (a.cycles - b.cycles) * factor
      return (a.soh_observed_pct - b.soh_observed_pct) * factor
    })
  }, [filter, query, sortBy, sortDir])

  return (
    <section className="rounded-2xl border border-slate-800/90 bg-slate-900/80 xl:col-span-2">
      <div className="flex flex-col gap-3 border-b border-slate-800/80 p-5">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-base font-semibold text-slate-100">Fleet Overview</h2>
              <StatusPill label="Demo Data" tone="demo" className="px-2 py-0.5 text-[10px]" />
            </div>
            <p className="mt-1 text-xs text-slate-400">
              Sample overview matching approved <code className="text-slate-300">batteries</code>{' '}
              schema fields. Showing {rows.length} of {DEMO_FLEET_ASSETS.length} demo assets.
            </p>
          </div>
          <div className="relative w-full sm:w-56">
            <SearchIcon className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
            <input
              type="search"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search code, model…"
              aria-label="Search demo fleet assets"
              className="w-full rounded-xl border border-slate-800 bg-slate-950/80 py-1.5 pl-9 pr-3 text-xs text-slate-100 placeholder:text-slate-500 focus:border-emerald-500/50 focus:outline-none focus:ring-1 focus:ring-emerald-500/40"
            />
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-1.5" role="group" aria-label="Filter fleet assets">
          {FILTER_OPTIONS.map((opt) => {
            const active = filter === opt.id
            return (
              <button
                key={opt.id}
                type="button"
                aria-pressed={active}
                onClick={() => setFilter(opt.id)}
                className={`rounded-lg border px-2.5 py-1 text-xs font-medium transition-colors focus-visible:outline-2 focus-visible:outline-emerald-400 ${
                  active
                    ? 'border-emerald-500/30 bg-emerald-500/12 text-emerald-300'
                    : 'border-slate-800 bg-slate-950/50 text-slate-400 hover:text-slate-200'
                }`}
              >
                {opt.label}
              </button>
            )
          })}
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full min-w-[680px] border-collapse text-left text-xs">
          <thead>
            <tr className="border-b border-slate-800/80 text-[11px] uppercase tracking-wider text-slate-500">
              <th className="px-5 py-3 font-semibold">Asset</th>
              <th className="px-3 py-3 font-semibold">Chemistry</th>
              <th className="px-3 py-3 font-semibold">Level</th>
              <th className="px-3 py-3 font-semibold">
                <button
                  type="button"
                  onClick={() => toggleSort('cycles')}
                  className="inline-flex items-center gap-1 hover:text-slate-200 focus-visible:outline-2 focus-visible:outline-emerald-400"
                >
                  <span>Cycles</span>
                  <SortIcon className="h-3 w-3" />
                </button>
              </th>
              <th className="px-3 py-3 font-semibold">
                <button
                  type="button"
                  onClick={() => toggleSort('soh')}
                  className="inline-flex items-center gap-1 hover:text-slate-200 focus-visible:outline-2 focus-visible:outline-emerald-400"
                >
                  <span>Latest SoH</span>
                  <SortIcon className="h-3 w-3" />
                </button>
              </th>
              <th className="px-3 py-3 font-semibold">EOL Gap</th>
              <th className="px-3 py-3 font-semibold">Temp</th>
              <th className="px-5 py-3 font-semibold text-right">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {rows.length === 0 ? (
              <tr>
                <td colSpan={8} className="px-5 py-8 text-center text-sm text-slate-400">
                  No demo assets match your current search or filter.
                </td>
              </tr>
            ) : (
              rows.map((asset) => {
                const status = STATUS_DISPLAY[asset.lifecycle_status] ?? STATUS_DISPLAY.archived
                const eolGap = asset.soh_observed_pct - asset.eol_soh_threshold_pct
                return (
                  <tr key={asset.id} className="transition-colors hover:bg-slate-800/35">
                    <td className="px-5 py-3.5">
                      <p className="font-mono font-medium text-slate-100">{asset.battery_code}</p>
                      <p className="text-[11px] text-slate-500">{asset.model_name}</p>
                    </td>
                    <td className="px-3 py-3.5">
                      <span className="rounded-md border border-slate-700/80 bg-slate-800/70 px-2 py-0.5 font-mono text-[11px] text-slate-200">
                        {asset.chemistry}
                      </span>
                    </td>
                    <td className="px-3 py-3.5 capitalize text-slate-400">{asset.asset_level}</td>
                    <td className="px-3 py-3.5 font-mono text-slate-200 tabular-nums">
                      {formatNumber(asset.cycles)}
                    </td>
                    <td className="px-3 py-3.5">
                      <div className="flex items-center gap-2">
                        <span className="w-11 font-mono font-medium text-slate-100 tabular-nums">
                          {asset.soh_observed_pct.toFixed(1)}%
                        </span>
                        <div
                          className="h-1.5 w-16 overflow-hidden rounded-full bg-slate-800"
                          aria-hidden="true"
                        >
                          <div
                            className={`h-full rounded-full ${sohBarColor(
                              asset.soh_observed_pct,
                              asset.eol_soh_threshold_pct,
                            )}`}
                            style={{ width: `${Math.min(100, asset.soh_observed_pct)}%` }}
                          />
                        </div>
                      </div>
                    </td>
                    <td
                      className={`px-3 py-3.5 font-mono tabular-nums ${
                        eolGap < 0 ? 'text-rose-300' : 'text-emerald-300'
                      }`}
                    >
                      {eolGap >= 0 ? '+' : ''}
                      {eolGap.toFixed(1)}%
                    </td>
                    <td className="px-3 py-3.5 font-mono text-slate-300 tabular-nums">
                      {asset.avg_temp_c.toFixed(1)} °C
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <StatusPill
                        label={status.label}
                        tone={status.tone}
                        className="px-2 py-0.5 text-[11px]"
                      />
                    </td>
                  </tr>
                )
              })
            )}
          </tbody>
        </table>
      </div>
    </section>
  )
}
