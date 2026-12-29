import { useState } from 'react'
import {
  Area,
  AreaChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  DEFAULT_EOL_ASSUMPTION_PCT,
  DEMO_CYCLE_SERIES,
  DEMO_SERIES_META,
} from '../data/demoData.js'
import StatusPill from './StatusPill.jsx'

const METRIC_TABS = [
  { id: 'soh', label: 'SoH (%)', unit: '%', domain: [68, 102] },
  { id: 'cap', label: 'Capacity (Ah)', unit: 'Ah', domain: [110, 180] },
  { id: 'temp', label: 'Max Temp (°C)', unit: '°C', domain: [22, 42] },
]

function DegradationTooltip({ active, payload, label, unit }) {
  if (!active || !payload?.length) return null
  return (
    <div className="rounded-xl border border-slate-700 bg-slate-950/95 px-3.5 py-2.5 text-xs shadow-xl">
      <p className="mb-1.5 font-semibold text-slate-200 tabular-nums">Cycle {label}</p>
      <ul className="space-y-1">
        {payload.map((entry) => (
          <li key={entry.dataKey} className="flex items-center justify-between gap-4">
            <span className="flex items-center gap-1.5 text-slate-300">
              <span
                className="h-2 w-2 rounded-full"
                style={{ backgroundColor: entry.color }}
                aria-hidden="true"
              />
              <span>{entry.name}</span>
            </span>
            <span className="font-mono font-medium text-slate-100 tabular-nums">
              {Number(entry.value).toFixed(1)} {unit}
            </span>
          </li>
        ))}
      </ul>
    </div>
  )
}

function BreakdownTooltip({ active, payload, total }) {
  if (!active || !payload?.length) return null
  const item = payload[0]
  const pct = total > 0 ? ((item.value / total) * 100).toFixed(0) : '0'
  return (
    <div className="rounded-xl border border-slate-700 bg-slate-950/95 px-3 py-2 text-xs shadow-xl">
      <p className="flex items-center gap-2 font-medium text-slate-100">
        <span
          className="h-2 w-2 rounded-full"
          style={{ backgroundColor: item.payload?.color }}
          aria-hidden="true"
        />
        <span>{item.name}</span>
      </p>
      <p className="mt-0.5 text-slate-400 tabular-nums">
        {item.value} assets ({pct}%)
      </p>
    </div>
  )
}

export default function HealthCharts({ summary }) {
  const [metric, setMetric] = useState('soh')
  const [enabledKeys, setEnabledKeys] = useState(['fleet_avg', 'vn_ev_022', 'vn_ev_014', 'vn_ev_007'])
  const [breakdownMode, setBreakdownMode] = useState('status')

  const activeMetric = METRIC_TABS.find((tab) => tab.id === metric) ?? METRIC_TABS[0]
  const breakdownData = breakdownMode === 'status' ? summary.byStatus : summary.byChemistry

  const toggleSeries = (key) => {
    setEnabledKeys((prev) => {
      if (prev.includes(key)) {
        return prev.length > 1 ? prev.filter((item) => item !== key) : prev
      }
      return [...prev, key]
    })
  }

  return (
    <div className="grid gap-4 xl:grid-cols-3">
      {/* Primary degradation chart */}
      <section className="rounded-2xl border border-slate-800/90 bg-slate-900/80 p-5 xl:col-span-2">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-base font-semibold text-slate-100">
                Battery Health Degradation Curves
              </h2>
              <StatusPill label="Demo Data" tone="demo" className="px-2 py-0.5 text-[10px]" />
            </div>
            <p className="mt-1 text-xs text-slate-400">
              Illustrative cycle-level progression across sample EV packs. Not trained ML forecasts.
            </p>
          </div>

          <div
            className="inline-flex rounded-xl border border-slate-800 bg-slate-950/80 p-1"
            role="tablist"
            aria-label="Chart metric"
          >
            {METRIC_TABS.map((tab) => {
              const selected = tab.id === metric
              return (
                <button
                  key={tab.id}
                  type="button"
                  role="tab"
                  aria-selected={selected}
                  onClick={() => setMetric(tab.id)}
                  className={`rounded-lg px-2.5 py-1 text-xs font-medium whitespace-nowrap transition-colors focus-visible:outline-2 focus-visible:outline-emerald-400 ${
                    selected
                      ? 'bg-emerald-500/15 text-emerald-300 ring-1 ring-emerald-500/25'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                >
                  {tab.label}
                </button>
              )
            })}
          </div>
        </div>

        <div className="mt-4 flex flex-wrap items-center gap-2">
          {DEMO_SERIES_META.map((series) => {
            const active = enabledKeys.includes(series.key)
            return (
              <button
                key={series.key}
                type="button"
                aria-pressed={active}
                onClick={() => toggleSeries(series.key)}
                className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium transition-opacity focus-visible:outline-2 focus-visible:outline-emerald-400 ${
                  active
                    ? 'border-slate-700 bg-slate-800/80 text-slate-200'
                    : 'border-slate-800 bg-slate-950/50 text-slate-500 opacity-65 hover:opacity-100'
                }`}
              >
                {series.key === 'fleet_avg' ? (
                  <span
                    className="h-0 w-3 border-t-2 border-dashed"
                    style={{ borderColor: series.color }}
                    aria-hidden="true"
                  />
                ) : (
                  <span
                    className="h-2 w-2 rounded-full"
                    style={{ backgroundColor: series.color }}
                    aria-hidden="true"
                  />
                )}
                <span>{series.label}</span>
              </button>
            )
          })}
        </div>

        <div className="mt-4 h-[300px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={DEMO_CYCLE_SERIES} margin={{ top: 14, right: 16, left: 0, bottom: 4 }}>
              <defs>
                {DEMO_SERIES_META.map((series) => (
                  <linearGradient key={series.key} id={`vn-grad-${series.key}`} x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor={series.color} stopOpacity={series.key === 'fleet_avg' ? 0.22 : 0.08} />
                    <stop offset="100%" stopColor={series.color} stopOpacity={0} />
                  </linearGradient>
                ))}
              </defs>
              <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" vertical={false} />
              <XAxis
                dataKey="cycle"
                stroke="#64748b"
                tick={{ fill: '#94a3b8', fontSize: 11 }}
                tickLine={false}
                axisLine={{ stroke: '#334155' }}
              />
              <YAxis
                domain={activeMetric.domain}
                stroke="#64748b"
                tick={{ fill: '#94a3b8', fontSize: 11 }}
                tickLine={false}
                axisLine={false}
                width={44}
                tickFormatter={(val) => `${val}`}
              />
              <Tooltip content={<DegradationTooltip unit={activeMetric.unit} />} />
              {metric === 'soh' ? (
                <ReferenceLine
                  y={DEFAULT_EOL_ASSUMPTION_PCT}
                  stroke="#f59e0b"
                  strokeDasharray="5 4"
                  strokeWidth={1.5}
                  label={{
                    value: '80% EOL assumption',
                    position: 'insideTopRight',
                    fill: '#fbbf24',
                    fontSize: 11,
                  }}
                />
              ) : null}
              {DEMO_SERIES_META.filter((s) => enabledKeys.includes(s.key))
                .sort((a, b) => Number(a.key === 'fleet_avg') - Number(b.key === 'fleet_avg'))
                .map((series) => {
                  const isAvg = series.key === 'fleet_avg'
                  return (
                    <Area
                      key={`${series.key}_${metric}`}
                      type="monotone"
                      dataKey={`${series.key}_${metric}`}
                      name={series.label}
                      stroke={series.color}
                      strokeWidth={isAvg ? 2.5 : 2}
                      strokeDasharray={isAvg ? '6 4' : undefined}
                      strokeOpacity={isAvg ? 1 : 0.9}
                      fill={`url(#vn-grad-${series.key})`}
                      dot={isAvg ? { r: 2.5, fill: series.color, stroke: '#0f172a', strokeWidth: 1 } : false}
                      activeDot={{ r: 4.5, strokeWidth: 1.5, stroke: '#0f172a' }}
                    />
                  )
                })}
            </AreaChart>
          </ResponsiveContainer>
        </div>

        <p className="mt-2 text-[11px] text-slate-500">
          {metric === 'soh'
            ? 'Fleet Avg uses a dashed emerald line with markers so overlapping curves remain readable. Amber line shows the 80% default configurable EOL SoH assumption (not a universal battery safety standard).'
            : `Fleet Avg uses a dashed emerald line with markers so overlapping curves remain readable across sample cycles 0–1,200 (${activeMetric.label}).`}
        </p>
      </section>

      {/* Secondary donut breakdown */}
      <section className="flex flex-col rounded-2xl border border-slate-800/90 bg-slate-900/80 p-5">
        <div className="space-y-2.5">
          <div className="flex items-center justify-between gap-2">
            <h2 className="whitespace-nowrap text-base font-semibold text-slate-100">
              Fleet Breakdown
            </h2>
            <StatusPill label="Demo" tone="demo" className="shrink-0 px-2 py-0.5 text-[10px]" />
          </div>
          <div className="flex items-center justify-between gap-2">
            <p className="text-xs text-slate-400">Distribution of {summary.total} sample assets.</p>
            <div className="inline-flex shrink-0 rounded-lg border border-slate-800 bg-slate-950/80 p-0.5">
              {['status', 'chemistry'].map((mode) => (
                <button
                  key={mode}
                  type="button"
                  onClick={() => setBreakdownMode(mode)}
                  className={`rounded-md px-2 py-1 text-[11px] font-medium capitalize transition-colors focus-visible:outline-2 focus-visible:outline-emerald-400 ${
                    breakdownMode === mode
                      ? 'bg-slate-800 text-slate-100'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                >
                  {mode}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="relative mt-4 h-[215px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={breakdownData}
                dataKey="value"
                nameKey="name"
                cx="50%"
                cy="50%"
                innerRadius="62%"
                outerRadius="86%"
                paddingAngle={3}
                stroke="none"
              >
                {breakdownData.map((entry) => (
                  <Cell key={entry.name} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip content={<BreakdownTooltip total={summary.total} />} />
            </PieChart>
          </ResponsiveContainer>
          <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
            <span className="text-2xl font-semibold text-slate-50 tabular-nums">
              {summary.total}
            </span>
            <span className="text-[11px] text-slate-400">Demo assets</span>
          </div>
        </div>

        <ul className="mt-4 space-y-2 border-t border-slate-800/80 pt-4 text-xs">
          {breakdownData.map((item) => {
            const pct = summary.total > 0 ? Math.round((item.value / summary.total) * 100) : 0
            return (
              <li key={item.name} className="flex items-center justify-between gap-2">
                <span className="flex items-center gap-2 text-slate-300">
                  <span
                    className="h-2.5 w-2.5 rounded-full"
                    style={{ backgroundColor: item.color }}
                    aria-hidden="true"
                  />
                  <span>{item.name}</span>
                </span>
                <span className="font-mono text-slate-200 tabular-nums">
                  {item.value} <span className="text-slate-500">({pct}%)</span>
                </span>
              </li>
            )
          })}
        </ul>
      </section>
    </div>
  )
}
