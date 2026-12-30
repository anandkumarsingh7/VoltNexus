import { useEffect, useState } from 'react'
import { Link, NavLink, useLocation } from 'react-router'
import { CORE_NAV_ITEMS, ROADMAP_MODULES } from '../data/roadmap.js'
import { ArrowLeftIcon, BrandMarkIcon, CloseIcon, MenuIcon, NavIcon, RefreshIcon, ShieldIcon } from './Icons.jsx'
import StatusPill from './StatusPill.jsx'

function resolveOverallTone(health) {
  if (health.loading) return { label: 'Checking API…', tone: 'neutral' }
  if (health.liveness.state === 'ok' && health.readiness.state === 'ready') {
    return { label: 'API & DB Ready', tone: 'ok' }
  }
  if (health.liveness.state === 'ok') {
    return { label: 'API Up · DB Not Ready', tone: 'warn' }
  }
  return { label: 'Backend Unreachable', tone: 'error' }
}

function SidebarContent({ onNavigate, isDemoRoute }) {
  const linkClass = ({ isActive }) =>
    `group flex items-center justify-between gap-2.5 rounded-xl px-3 py-2 text-sm font-medium transition-colors focus-visible:outline-2 focus-visible:outline-emerald-400 ${
      isActive
        ? 'bg-emerald-500/12 text-emerald-300 ring-1 ring-emerald-500/25'
        : 'text-slate-300 hover:bg-slate-800/70 hover:text-slate-50'
    }`

  return (
    <div className="flex h-full flex-col">
      <Link
        to="/"
        onClick={onNavigate}
        className="flex items-center gap-3 px-4 py-5 focus-visible:outline-2 focus-visible:outline-emerald-400"
      >
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-emerald-500/15 text-emerald-400 ring-1 ring-emerald-500/30">
          <BrandMarkIcon className="h-5 w-5" />
        </div>
        <div className="min-w-0">
          <p className="truncate text-base font-semibold tracking-tight text-slate-50">
            VoltNexus
          </p>
          <p className="truncate text-[11px] font-medium text-slate-400">
            Battery Lifecycle Platform
          </p>
        </div>
      </Link>

      <nav className="flex-1 space-y-6 overflow-y-auto px-3 pb-6" aria-label="Primary">
        <div>
          <p className="px-3 pb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            Core Platform
          </p>
          <ul className="space-y-1">
            {CORE_NAV_ITEMS.map((item) => {
              const targetTo = item.to === '/dashboard' && isDemoRoute ? '/demo' : item.to
              return (
                <li key={item.to}>
                  <NavLink to={targetTo} onClick={onNavigate} className={linkClass}>
                    <span className="flex min-w-0 items-center gap-2.5">
                      <NavIcon name={item.icon} />
                      <span className="truncate">{item.label}</span>
                    </span>
                    {item.badge ? (
                      <span className="rounded-md bg-slate-800 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-slate-400">
                        {item.badge}
                      </span>
                    ) : null}
                  </NavLink>
                </li>
              )
            })}
          </ul>
        </div>

        <div>
          <p className="px-3 pb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            Roadmap Modules
          </p>
          <ul className="space-y-1">
            {ROADMAP_MODULES.map((mod) => (
              <li key={mod.slug}>
                <NavLink
                  to={`/roadmap/${mod.slug}`}
                  onClick={onNavigate}
                  className={linkClass}
                >
                  <span className="flex min-w-0 items-center gap-2.5">
                    <NavIcon name={mod.icon} />
                    <span className="truncate">{mod.shortLabel}</span>
                  </span>
                  <span className="rounded-md bg-slate-800/80 px-1.5 py-0.5 text-[10px] font-medium text-slate-400">
                    Plan
                  </span>
                </NavLink>
              </li>
            ))}
          </ul>
        </div>
      </nav>

      <div className="space-y-2.5 border-t border-slate-800/80 p-4">
        <Link
          to="/"
          onClick={onNavigate}
          className="flex items-center gap-2 rounded-xl border border-slate-800 bg-slate-900/70 px-3 py-2 text-xs font-medium text-slate-300 transition-colors hover:border-slate-700 hover:text-white focus-visible:outline-2 focus-visible:outline-emerald-400"
        >
          <ArrowLeftIcon className="h-3.5 w-3.5 text-emerald-400" />
          <span>Back to Public Home</span>
        </Link>
        <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3">
          <div className="flex items-center gap-2 text-xs font-medium text-slate-300">
            <ShieldIcon className="h-4 w-4 shrink-0 text-emerald-400" />
            <span>Data Source Notice</span>
          </div>
          <p className="mt-1 text-[11px] leading-relaxed text-slate-500">
            Dashboard metrics use illustrative demo data. Only /health and /health/ready
            are live API and database probes.
          </p>
        </div>
      </div>
    </div>
  )
}

export default function AppLayout({ health, children }) {
  const location = useLocation()
  const [drawerKey, setDrawerKey] = useState(null)
  const drawerOpen = drawerKey === location.key
  const isDemoRoute = location.pathname === '/demo'
  const showDemoPill = isDemoRoute || location.pathname === '/dashboard'
  const overall = resolveOverallTone(health)

  useEffect(() => {
    if (!drawerOpen) return undefined
    const handleKeyDown = (event) => {
      if (event.key === 'Escape') {
        setDrawerKey(null)
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [drawerOpen])

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <div
        className="pointer-events-none fixed inset-x-0 top-0 h-72 bg-[radial-gradient(ellipse_at_top,rgba(16,185,129,0.10),transparent_65%)]"
        aria-hidden="true"
      />

      {/* Desktop Sidebar */}
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 border-r border-slate-800/80 bg-slate-950/95 lg:block">
        <SidebarContent onNavigate={undefined} isDemoRoute={isDemoRoute} />
      </aside>

      {/* Mobile Drawer */}
      {drawerOpen ? (
        <div className="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true" aria-label="Navigation menu">
          <button
            type="button"
            aria-label="Close navigation menu"
            onClick={() => setDrawerKey(null)}
            className="fixed inset-0 bg-slate-950/75 backdrop-blur-xs"
          />
          <aside className="fixed inset-y-0 left-0 z-10 w-72 max-w-[85vw] border-r border-slate-800 bg-slate-950 shadow-2xl">
            <div className="absolute right-3 top-4">
              <button
                type="button"
                onClick={() => setDrawerKey(null)}
                aria-label="Close navigation menu"
                className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-slate-800 text-slate-400 hover:bg-slate-800 hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-emerald-400"
              >
                <CloseIcon className="h-4 w-4" />
              </button>
            </div>
            <SidebarContent onNavigate={() => setDrawerKey(null)} isDemoRoute={isDemoRoute} />
          </aside>
        </div>
      ) : null}

      <div className="relative flex min-h-screen flex-col lg:pl-64">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between gap-3 border-b border-slate-800/80 bg-slate-950/85 px-4 backdrop-blur-md sm:px-6 lg:px-8">
          <div className="flex min-w-0 items-center gap-3">
            <button
              type="button"
              onClick={() => setDrawerKey(location.key)}
              aria-label="Open navigation menu"
              className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-800 bg-slate-900 text-slate-300 hover:bg-slate-800 hover:text-slate-100 focus-visible:outline-2 focus-visible:outline-emerald-400 lg:hidden"
            >
              <MenuIcon className="h-5 w-5" />
            </button>
            <div className="min-w-0">
              <p className="truncate text-sm font-medium text-slate-200">
                VoltNexus Workspace
              </p>
              <p className="hidden truncate text-xs text-slate-500 sm:block">
                EV Battery Lifecycle Intelligence &amp; Circular Energy Platform
              </p>
            </div>
          </div>

          <div className="flex shrink-0 items-center gap-2">
            {showDemoPill ? (
              <StatusPill label="Demo Data" tone="demo" className="hidden sm:inline-flex" />
            ) : null}
            <StatusPill label={overall.label} tone={overall.tone} />
            <button
              type="button"
              onClick={health.refresh}
              disabled={health.loading}
              aria-label="Refresh backend health status"
              title="Refresh live /health and /health/ready status"
              className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-slate-800 bg-slate-900 text-slate-300 transition-colors hover:border-emerald-500/40 hover:text-emerald-300 focus-visible:outline-2 focus-visible:outline-emerald-400 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <RefreshIcon className={`h-3.5 w-3.5 ${health.loading ? 'animate-spin' : ''}`} />
            </button>
            <Link
              to="/login"
              className="hidden rounded-lg border border-slate-700 bg-slate-900/90 px-2.5 py-1.5 text-xs font-medium text-slate-200 transition-colors hover:border-emerald-500/40 hover:text-emerald-300 focus-visible:outline-2 focus-visible:outline-emerald-400 md:inline-flex"
              title="Authentication UI connects in Step 2C"
            >
              Sign In
            </Link>
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
          {children}
        </main>

        <footer className="border-t border-slate-800/70 px-4 py-4 text-xs text-slate-500 sm:px-6 lg:px-8">
          <div className="mx-auto flex max-w-7xl flex-col gap-1 sm:flex-row sm:items-center sm:justify-between">
            <span>VoltNexus · React 19, Vite 8, Tailwind CSS 4, FastAPI &amp; PostgreSQL</span>
            <span>Dashboard overview uses labelled demo data; health probes are live.</span>
          </div>
        </footer>
      </div>
    </div>
  )
}
