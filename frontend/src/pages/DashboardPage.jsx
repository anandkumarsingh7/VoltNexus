import { useMemo } from 'react'
import { Link } from 'react-router'
import DemoBanner from '../components/DemoBanner.jsx'
import FleetTable from '../components/FleetTable.jsx'
import HealthCharts from '../components/HealthCharts.jsx'
import {
  AlertTriangleIcon,
  ArrowRightIcon,
  BatteryIcon,
  CheckCircleIcon,
  NavIcon,
  RefreshIcon,
  TrendingUpIcon,
} from '../components/Icons.jsx'
import KpiCard from '../components/KpiCard.jsx'
import PageHeader from '../components/PageHeader.jsx'
import RecentActivityCard from '../components/RecentActivityCard.jsx'
import StatusPill from '../components/StatusPill.jsx'
import { computeDemoSummary, DEFAULT_EOL_ASSUMPTION_PCT } from '../data/demoData.js'
import { ROADMAP_MODULES } from '../data/roadmap.js'
import { useDocumentMeta } from '../hooks/useDocumentMeta.js'
import { formatTimeIN } from '../utils/formatters.js'

function livenessBadge(liveness, loading) {
  if (loading) return { label: 'Checking…', tone: 'neutral' }
  if (liveness.state === 'ok') return { label: 'Online', tone: 'ok' }
  return { label: 'Unreachable', tone: 'error' }
}

function readinessBadge(readiness, loading) {
  if (loading) return { label: 'Checking…', tone: 'neutral' }
  if (readiness.state === 'ready') return { label: 'Ready', tone: 'ok' }
  if (readiness.state === 'not_ready') return { label: 'Not Ready (503)', tone: 'warn' }
  return { label: 'Unreachable', tone: 'error' }
}

export default function DashboardPage({ health, demoMode = false }) {
  const { loading, liveness, readiness, checkedAt, refresh } = health
  const liveTone = livenessBadge(liveness, loading)
  const readyTone = readinessBadge(readiness, loading)
  const summary = useMemo(() => computeDemoSummary(), [])

  useDocumentMeta(
    demoMode ? 'Interactive Demo' : 'Dashboard Preview',
    'VoltNexus EV battery fleet dashboard preview with clearly labelled sample data and live /health and /health/ready probes.',
  )

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow={demoMode ? 'Interactive Demo · Sample Data Only' : 'Workspace Preview · Auth UI Step 2C'}
        title="EV Battery Intelligence Dashboard"
        description={
          demoMode
            ? 'Public Tech Expo and evaluator walkthrough using 12 illustrative demo assets alongside live backend health probes.'
            : 'Unified lifecycle health overview combining live backend status probes with an illustrative demo EV fleet preview. Protected login gating arrives in Step 2C.'
        }
        actions={
          <div className="flex flex-wrap items-center gap-2">
            {demoMode ? (
              <Link
                to="/signup"
                className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-500 px-3.5 py-2 text-sm font-semibold text-slate-950 transition-colors hover:bg-emerald-400 focus-visible:outline-2 focus-visible:outline-emerald-400"
              >
                <span>Get Started</span>
                <ArrowRightIcon className="h-4 w-4" />
              </Link>
            ) : null}
            <button
              type="button"
              onClick={refresh}
              disabled={loading}
              className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900 px-3.5 py-2 text-sm font-medium text-slate-100 transition-colors hover:border-emerald-500/50 hover:bg-slate-800 focus-visible:outline-2 focus-visible:outline-emerald-400 disabled:cursor-not-allowed disabled:opacity-60"
            >
              <RefreshIcon className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
              <span>{loading ? 'Checking…' : 'Refresh status'}</span>
            </button>
          </div>
        }
      />

      <DemoBanner />

      {/* Compact Live System Strip */}
      <section
        aria-label="Live backend status"
        className="flex flex-col gap-3 rounded-2xl border border-slate-800/90 bg-slate-900/65 px-4 py-3 text-xs sm:flex-row sm:flex-wrap sm:items-center sm:justify-between"
      >
        <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
          <div className="flex items-center gap-2">
            <span className="font-mono text-[11px] text-slate-400">GET /health</span>
            <StatusPill label={liveTone.label} tone={liveTone.tone} className="px-2 py-0.5 text-[11px]" />
            {liveness.service ? (
              <span className="hidden font-mono text-[11px] text-slate-500 md:inline">
                {liveness.service}
                {liveness.phase !== null && liveness.phase !== undefined ? ` · phase ${liveness.phase}` : ''}
              </span>
            ) : null}
          </div>
          <div className="flex items-center gap-2">
            <span className="font-mono text-[11px] text-slate-400">GET /health/ready</span>
            <StatusPill label={readyTone.label} tone={readyTone.tone} className="px-2 py-0.5 text-[11px]" />
            {readiness.statusCode ? (
              <span className="hidden font-mono text-[11px] text-slate-500 md:inline">
                HTTP {readiness.statusCode}
              </span>
            ) : null}
          </div>
        </div>
        <span className="text-[11px] text-slate-500">
          Live probe checked: {formatTimeIN(checkedAt)}
        </span>
      </section>

      {/* KPI Cards */}
      <section aria-labelledby="kpi-heading">
        <h2 id="kpi-heading" className="sr-only">
          Demo fleet key performance indicators
        </h2>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <KpiCard
            icon={<BatteryIcon className="h-4.5 w-4.5" />}
            accent="emerald"
            label="Total Fleet Assets"
            value={summary.total}
            subtext={`${summary.levelCounts.pack} packs · ${summary.levelCounts.module} modules · ${summary.levelCounts.cell} cell`}
          />
          <KpiCard
            icon={<TrendingUpIcon className="h-4.5 w-4.5" />}
            accent="sky"
            label="Avg. Observed SoH"
            value={`${summary.avgSoh.toFixed(1)}%`}
            progressPct={summary.avgSoh}
            progressTone="bg-emerald-400"
            subtext={`Above ${DEFAULT_EOL_ASSUMPTION_PCT}% EOL assumption (+${(summary.avgSoh - DEFAULT_EOL_ASSUMPTION_PCT).toFixed(1)}%)`}
          />
          <KpiCard
            icon={<AlertTriangleIcon className="h-4.5 w-4.5" />}
            accent="amber"
            label={`Below ${DEFAULT_EOL_ASSUMPTION_PCT}% EOL Assumption`}
            value={summary.belowEol}
            subtext="Flagged for review or second-life screening"
          />
          <KpiCard
            icon={<CheckCircleIcon className="h-4.5 w-4.5" />}
            accent="slate"
            label="Active Assets"
            value={summary.statusCounts.active}
            subtext={`${summary.statusCounts.second_life} second-life · ${summary.statusCounts.retired} retired · ${summary.statusCounts.archived} archived`}
          />
        </div>
      </section>

      {/* Interactive Health & Breakdown Charts */}
      <HealthCharts summary={summary} />

      {/* Fleet Overview Table + Recent Activity */}
      <div className="grid gap-4 xl:grid-cols-3">
        <FleetTable />
        <RecentActivityCard />
      </div>

      {/* Roadmap Modules */}
      <section aria-labelledby="roadmap-heading">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h2
            id="roadmap-heading"
            className="text-sm font-semibold uppercase tracking-wider text-slate-400"
          >
            Roadmap Modules (Phase 2+)
          </h2>
          <span className="text-xs text-slate-500">Planned — not yet implemented</span>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {ROADMAP_MODULES.map((mod) => (
            <Link
              key={mod.slug}
              to={`/roadmap/${mod.slug}`}
              className="group flex flex-col justify-between rounded-2xl border border-slate-800/80 bg-slate-900/50 p-4 transition-colors hover:border-slate-700 hover:bg-slate-900/80 focus-visible:outline-2 focus-visible:outline-emerald-400"
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="flex h-8 w-8 items-center justify-center rounded-lg border border-slate-800 bg-slate-950/70 text-slate-300 group-hover:text-emerald-400">
                    <NavIcon name={mod.icon} className="h-4 w-4" />
                  </span>
                  <StatusPill label="Planned" tone="neutral" className="px-2 py-0.5 text-[10px]" />
                </div>
                <h3 className="mt-3 text-sm font-semibold text-slate-100">{mod.title}</h3>
                <p className="mt-1 line-clamp-2 text-xs leading-relaxed text-slate-400">
                  {mod.summary}
                </p>
              </div>
              <span className="mt-3 inline-flex items-center gap-1 text-xs font-medium text-slate-400 group-hover:text-emerald-400">
                <span>View plan</span>
                <ArrowRightIcon className="h-3.5 w-3.5" />
              </span>
            </Link>
          ))}
        </div>
      </section>

      {/* Transparency Assumptions Notice */}
      <section className="rounded-2xl border border-slate-800/80 bg-slate-900/40 px-5 py-4 text-xs leading-relaxed text-slate-400">
        <p>
          <span className="font-semibold text-slate-200">Assumptions &amp; model status:</span>{' '}
          All dashboard KPIs, charts, fleet rows, and activity entries above are{' '}
          <span className="text-amber-200">demo data</span> for UI verification only. The{' '}
          <span className="text-slate-200">80% EOL SoH</span> threshold is a configurable project
          assumption—<span className="text-slate-200">not</span> a universal battery safety
          standard. <span className="text-slate-200">NASA PCoE</span> remains an unfinalized
          candidate dataset, and no SoH/RUL ML model is trained yet.
        </p>
      </section>
    </div>
  )
}
