import { Link } from 'react-router'
import {
  ArrowLeftIcon,
  ArrowRightIcon,
  CheckCircleIcon,
  LockIcon,
  RefreshIcon,
  ShieldIcon,
} from '../components/Icons.jsx'
import StatusPill from '../components/StatusPill.jsx'
import { useDocumentMeta } from '../hooks/useDocumentMeta.js'
import { formatTimeIN } from '../utils/formatters.js'

const MODE_COPY = {
  login: {
    eyebrow: 'Authentication · Step 2C Pending',
    title: 'Sign in UI is under implementation',
    description:
      'The backend authentication API is complete and tested against voltnexus_test_db. Interactive sign-in forms, access-token memory handling, and session management screens will connect in Step 2C.',
    nextItems: [
      'Email and password login connected to POST /api/v1/auth/login',
      '403 email_not_verified guidance linking straight to 6-digit OTP verification',
      'Forgot-password and OTP reset flows with generic privacy-safe feedback',
      'Protected /dashboard access with automatic HttpOnly refresh rotation',
    ],
    altLink: '/signup',
    altLabel: 'View Get Started status',
  },
  signup: {
    eyebrow: 'Authentication · Step 2C Pending',
    title: 'Account registration UI is under implementation',
    description:
      'Account signup, email OTP verification, and password security APIs are implemented in the backend. Interactive registration forms and live SMTP email delivery verification will ship in Step 2C.',
    nextItems: [
      'Account creation connected to POST /api/v1/auth/signup',
      '6-digit email OTP verification screen with resend guidance',
      'Real SMTP relay configuration and end-to-end delivery verification',
      'Security settings for password changes and per-device session revocation',
    ],
    altLink: '/login',
    altLabel: 'View Sign In status',
  },
}

function resolveHealthPill(health) {
  if (health.loading) return { label: 'Checking API…', tone: 'neutral' }
  if (health.liveness.state === 'ok' && health.readiness.state === 'ready') {
    return { label: 'API & DB Ready', tone: 'ok' }
  }
  if (health.liveness.state === 'ok') {
    return { label: 'API Up · DB Not Ready', tone: 'warn' }
  }
  return { label: 'Backend Unreachable', tone: 'error' }
}

export default function AuthPendingPage({ mode = 'login', health }) {
  const copy = MODE_COPY[mode] ?? MODE_COPY.login
  const status = resolveHealthPill(health)

  useDocumentMeta(
    mode === 'signup' ? 'Get Started' : 'Sign In',
    'VoltNexus authentication UI handoff page. Interactive forms connect to /api/v1/auth in Step 2C.',
  )

  return (
    <section className="mx-auto max-w-3xl px-4 py-14 sm:px-6 sm:py-20 lg:px-8">
      <Link
        to="/"
        className="inline-flex items-center gap-1.5 rounded-lg text-sm font-medium text-slate-400 transition-colors hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-emerald-400"
      >
        <ArrowLeftIcon className="h-4 w-4" />
        <span>Back to VoltNexus home</span>
      </Link>

      <div className="mt-6 rounded-3xl border border-slate-800/90 bg-slate-900/80 p-6 shadow-xl sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl border border-emerald-500/30 bg-emerald-500/12 text-emerald-400">
              <LockIcon className="h-5 w-5" />
            </span>
            <p className="font-mono text-[11px] font-semibold uppercase tracking-wider text-emerald-400">
              {copy.eyebrow}
            </p>
          </div>
          <StatusPill label="No Simulated Auth" tone="warn" className="px-2.5 py-0.5 text-[11px]" />
        </div>

        <h1 className="mt-5 text-2xl font-semibold tracking-tight text-white sm:text-3xl">
          {copy.title}
        </h1>
        <p className="mt-3 text-sm leading-relaxed text-slate-300 sm:text-base">
          {copy.description}
        </p>

        {/* Honest notice box */}
        <div
          role="note"
          className="mt-6 rounded-2xl border border-amber-500/25 bg-amber-500/8 px-4 py-3 text-xs leading-relaxed text-amber-100"
        >
          <span className="font-semibold text-amber-200">Transparency notice:</span> This page does
          not accept passwords, simulate login, or create sessions. Real authentication forms and
          protected routes are intentionally scoped to Step 2C.
        </div>

        {/* Planned Step 2C checklist */}
        <div className="mt-6">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Connecting in Step 2C
          </h2>
          <ul className="mt-3 space-y-2.5">
            {copy.nextItems.map((item) => (
              <li
                key={item}
                className="flex items-start gap-2.5 rounded-xl border border-slate-800 bg-slate-950/60 px-3.5 py-2.5 text-sm text-slate-300"
              >
                <CheckCircleIcon className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>

        {/* Live backend connectivity strip */}
        <div className="mt-6 flex flex-col gap-3 rounded-2xl border border-slate-800/90 bg-slate-950/70 px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex flex-wrap items-center gap-2.5 text-xs">
            <ShieldIcon className="h-4 w-4 text-emerald-400" />
            <span className="text-slate-300">Backend probe:</span>
            <StatusPill label={status.label} tone={status.tone} className="px-2 py-0.5 text-[11px]" />
            <span className="text-[11px] text-slate-500">
              {formatTimeIN(health.checkedAt)}
            </span>
          </div>
          <button
            type="button"
            onClick={health.refresh}
            disabled={health.loading}
            className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs font-medium text-slate-200 hover:border-emerald-500/40 hover:text-emerald-300 focus-visible:outline-2 focus-visible:outline-emerald-400 disabled:opacity-50"
          >
            <RefreshIcon className={`h-3.5 w-3.5 ${health.loading ? 'animate-spin' : ''}`} />
            <span>{health.loading ? 'Checking…' : 'Refresh'}</span>
          </button>
        </div>

        <div className="mt-7 flex flex-col gap-3 sm:flex-row sm:flex-wrap sm:items-center">
          <Link
            to="/demo"
            className="inline-flex min-h-11 items-center justify-center gap-2 rounded-xl bg-emerald-500 px-5 py-2.5 text-sm font-semibold text-slate-950 transition-colors hover:bg-emerald-400 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-400"
          >
            <span>Explore Interactive Demo</span>
            <ArrowRightIcon className="h-4 w-4" />
          </Link>
          <Link
            to={copy.altLink}
            className="inline-flex min-h-11 items-center justify-center rounded-xl border border-slate-700 bg-slate-950/70 px-4 py-2.5 text-sm font-medium text-slate-200 hover:bg-slate-800 focus-visible:outline-2 focus-visible:outline-emerald-400"
          >
            {copy.altLabel}
          </Link>
        </div>
      </div>
    </section>
  )
}
