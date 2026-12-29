import { Link } from 'react-router'
import { ROADMAP_MODULES } from '../data/roadmap.js'
import {
  ArrowRightIcon,
  BatteryIcon,
  NavIcon,
  RefreshIcon,
  ShieldIcon,
  UploadIcon,
} from '../components/Icons.jsx'
import PageHeader from '../components/PageHeader.jsx'
import StatusPill from '../components/StatusPill.jsx'

function formatCheckedTime(date) {
  if (!date) return 'Not checked yet'
  return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
}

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

export default function DashboardPage({ health }) {
  const { loading, liveness, readiness, checkedAt, refresh } = health
  const liveTone = livenessBadge(liveness, loading)
  const readyTone = readinessBadge(readiness, loading)

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow="Phase 2 · Frontend Foundation"
        title="Platform Overview"
        description="Live backend liveness and database readiness monitoring, alongside honest placeholders for upcoming VoltNexus milestones."
        actions={
          <button
            type="button"
            onClick={refresh}
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900 px-3.5 py-2 text-sm font-medium text-slate-100 transition-colors hover:border-emerald-500/50 hover:bg-slate-800 focus-visible:outline-2 focus-visible:outline-emerald-400 disabled:cursor-not-allowed disabled:opacity-60"
          >
            <RefreshIcon className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
            <span>{loading ? 'Checking…' : 'Refresh status'}</span>
          </button>
        }
      />

      {/* Live System Status */}
      <section aria-labelledby="system-status-heading">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h2 id="system-status-heading" className="text-sm font-semibold uppercase tracking-wider text-slate-400">
            Live System Status
          </h2>
          <p className="text-xs text-slate-500">Last checked: {formatCheckedTime(checkedAt)}</p>
        </div>

        <div className="grid gap-4 md:grid-cols-3">
          <article className="rounded-2xl border border-slate-800/90 bg-slate-900/75 p-5">
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-xs font-medium text-slate-400">API Liveness</p>
                <p className="mt-1 font-mono text-xs text-emerald-400">GET /health</p>
              </div>
              <StatusPill label={liveTone.label} tone={liveTone.tone} />
            </div>
            <dl className="mt-4 space-y-1.5 text-sm">
              <div className="flex items-center justify-between gap-2">
                <dt className="text-slate-500">Service</dt>
                <dd className="font-mono text-xs text-slate-200">
                  {liveness.service ?? '—'}
                </dd>
              </div>
              <div className="flex items-center justify-between gap-2">
                <dt className="text-slate-500">Reported Phase</dt>
                <dd className="font-mono text-xs text-slate-200">
                  {liveness.phase !== null && liveness.phase !== undefined
                    ? String(liveness.phase)
                    : '—'}
                </dd>
              </div>
              {liveness.credentialsConfigured !== null ? (
                <div className="flex items-center justify-between gap-2">
                  <dt className="text-slate-500">DB Creds Set</dt>
                  <dd className="text-xs font-medium text-slate-200">
                    {liveness.credentialsConfigured ? 'Yes' : 'No'}
                  </dd>
                </div>
              ) : null}
            </dl>
            {liveness.error ? (
              <p className="mt-3 rounded-lg border border-rose-500/20 bg-rose-500/5 px-3 py-2 text-xs text-rose-300">
                {liveness.error}
              </p>
            ) : null}
          </article>

          <article className="rounded-2xl border border-slate-800/90 bg-slate-900/75 p-5">
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-xs font-medium text-slate-400">Database Readiness</p>
                <p className="mt-1 font-mono text-xs text-emerald-400">GET /health/ready</p>
              </div>
              <StatusPill label={readyTone.label} tone={readyTone.tone} />
            </div>
            <dl className="mt-4 space-y-1.5 text-sm">
              <div className="flex items-center justify-between gap-2">
                <dt className="text-slate-500">Probe Status</dt>
                <dd className="font-mono text-xs text-slate-200">
                  {readiness.databaseStatus ?? '—'}
                </dd>
              </div>
              <div className="flex items-center justify-between gap-2">
                <dt className="text-slate-500">HTTP Code</dt>
                <dd className="font-mono text-xs text-slate-200">
                  {readiness.statusCode ? String(readiness.statusCode) : '—'}
                </dd>
              </div>
            </dl>
            {readiness.error ? (
              <p className="mt-3 rounded-lg border border-amber-500/20 bg-amber-500/5 px-3 py-2 text-xs text-amber-200">
                {readiness.error}
              </p>
            ) : (
              <p className="mt-3 text-xs text-slate-500">
                Executes a pooled <code className="text-slate-400">SELECT 1</code> probe without
                exposing connection details.
              </p>
            )}
          </article>

          <article className="rounded-2xl border border-slate-800/90 bg-slate-900/75 p-5">
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-center gap-2">
                <ShieldIcon className="h-4 w-4 text-emerald-400" />
                <p className="text-xs font-medium text-slate-400">User Authentication</p>
              </div>
              <StatusPill label="Pending (M3)" tone="neutral" />
            </div>
            <p className="mt-4 text-sm leading-relaxed text-slate-300">
              Signup, login, and strict per-user battery isolation are scheduled for Backend
              Milestone 3.
            </p>
            <p className="mt-2 text-xs text-slate-500">
              Planned design: short-lived in-memory access token + secure HttpOnly refresh cookie.
            </p>
          </article>
        </div>
      </section>

      {/* Core MVP Workspace Queue */}
      <section aria-labelledby="core-modules-heading">
        <div className="mb-3">
          <h2 id="core-modules-heading" className="text-sm font-semibold uppercase tracking-wider text-slate-400">
            Core MVP Modules
          </h2>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          <Link
            to="/batteries"
            className="group flex flex-col justify-between rounded-2xl border border-slate-800/90 bg-slate-900/70 p-5 transition-colors hover:border-emerald-500/40 hover:bg-slate-900 focus-visible:outline-2 focus-visible:outline-emerald-400"
          >
            <div>
              <div className="flex items-start justify-between gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-slate-800 bg-slate-950/80 text-emerald-400">
                  <BatteryIcon className="h-5 w-5" />
                </div>
                <StatusPill label="UI Ready · API M4" tone="neutral" />
              </div>
              <h3 className="mt-4 text-base font-semibold text-slate-100">Battery Registry</h3>
              <p className="mt-1.5 text-sm leading-relaxed text-slate-400">
                Register EV cells, modules, and packs with chemistry, nominal capacity, and
                configurable EOL SoH threshold assumptions.
              </p>
            </div>
            <div className="mt-4 inline-flex items-center gap-1.5 text-xs font-medium text-emerald-400 group-hover:gap-2 transition-all">
              <span>Open view</span>
              <ArrowRightIcon className="h-3.5 w-3.5" />
            </div>
          </Link>

          <Link
            to="/ingestions"
            className="group flex flex-col justify-between rounded-2xl border border-slate-800/90 bg-slate-900/70 p-5 transition-colors hover:border-emerald-500/40 hover:bg-slate-900 focus-visible:outline-2 focus-visible:outline-emerald-400"
          >
            <div>
              <div className="flex items-start justify-between gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-slate-800 bg-slate-950/80 text-emerald-400">
                  <UploadIcon className="h-5 w-5" />
                </div>
                <StatusPill label="UI Ready · API M5" tone="neutral" />
              </div>
              <h3 className="mt-4 text-base font-semibold text-slate-100">
                Strict CSV Ingestions
              </h3>
              <p className="mt-1.5 text-sm leading-relaxed text-slate-400">
                Upload one cycle-summary CSV per battery with strict validation, SHA-256 duplicate
                checks, and actionable error reporting.
              </p>
            </div>
            <div className="mt-4 inline-flex items-center gap-1.5 text-xs font-medium text-emerald-400 group-hover:gap-2 transition-all">
              <span>View ingestion spec</span>
              <ArrowRightIcon className="h-3.5 w-3.5" />
            </div>
          </Link>
        </div>
      </section>

      {/* Preserved Roadmap */}
      <section aria-labelledby="roadmap-heading">
        <div className="mb-3">
          <h2 id="roadmap-heading" className="text-sm font-semibold uppercase tracking-wider text-slate-400">
            Roadmap Modules (Phase 2+)
          </h2>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {ROADMAP_MODULES.map((mod) => (
            <Link
              key={mod.slug}
              to={`/roadmap/${mod.slug}`}
              className="group flex flex-col justify-between rounded-2xl border border-slate-800/80 bg-slate-900/50 p-5 transition-colors hover:border-slate-700 hover:bg-slate-900/80 focus-visible:outline-2 focus-visible:outline-emerald-400"
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="flex h-9 w-9 items-center justify-center rounded-lg border border-slate-800 bg-slate-950/70 text-slate-300 group-hover:text-emerald-400">
                    <NavIcon name={mod.icon} className="h-4 w-4" />
                  </span>
                  <StatusPill label="Planned" tone="neutral" />
                </div>
                <h3 className="mt-3.5 text-sm font-semibold text-slate-100">{mod.title}</h3>
                <p className="mt-1.5 line-clamp-3 text-xs leading-relaxed text-slate-400">
                  {mod.summary}
                </p>
              </div>
              <span className="mt-4 inline-flex items-center gap-1 text-xs font-medium text-slate-400 group-hover:text-emerald-400">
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
          <span className="font-semibold text-slate-200">Assumptions &amp; data status:</span>{' '}
          The default <span className="text-slate-200">80% EOL SoH</span> threshold is a
          configurable project assumption, <span className="text-slate-200">not</span> a universal
          battery safety standard. <span className="text-slate-200">NASA PCoE</span> remains an
          unfinalized candidate dataset pending schema, unit, and licensing validation. No SoH or
          RUL ML model is trained yet.
        </p>
      </section>
    </div>
  )
}
