import { useEffect, useState } from 'react'
import { Link, useLocation } from 'react-router'
import { PUBLIC_NAV_LINKS } from '../data/platformContent.js'
import { ArrowRightIcon, BrandMarkIcon, CloseIcon, MenuIcon } from './Icons.jsx'

const CURRENT_YEAR = new Date().getFullYear()

export default function PublicLayout({ children }) {
  const location = useLocation()
  const [menuKey, setMenuKey] = useState(null)
  const menuOpen = menuKey === location.key

  useEffect(() => {
    if (!menuOpen) return undefined
    const handleKeyDown = (event) => {
      if (event.key === 'Escape') {
        setMenuKey(null)
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [menuOpen])

  return (
    <div className="min-h-screen overflow-x-clip bg-volt-bg text-slate-100">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[60] focus:rounded-lg focus:bg-emerald-500 focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-slate-950 focus:outline-none"
      >
        Skip to main content
      </a>

      {/* Subtle architectural background grid & top glow */}
      <div
        className="pointer-events-none fixed inset-x-0 top-0 h-[34rem] bg-[radial-gradient(ellipse_at_top,rgba(16,185,129,0.12),transparent_65%)]"
        aria-hidden="true"
      />

      <header className="sticky top-0 z-40 border-b border-slate-800/80 bg-volt-bg/85 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
          <Link
            to="/"
            className="flex shrink-0 items-center gap-2.5 rounded-lg focus-visible:outline-2 focus-visible:outline-emerald-400"
          >
            <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-emerald-500/15 text-emerald-400 ring-1 ring-emerald-500/30">
              <BrandMarkIcon className="h-4.5 w-4.5" />
            </span>
            <span className="text-base font-semibold tracking-tight text-white">VoltNexus</span>
          </Link>

          <nav className="hidden items-center gap-6 lg:flex" aria-label="Primary">
            {PUBLIC_NAV_LINKS.map((item) => (
              <a
                key={item.href}
                href={item.href}
                className="rounded-md text-sm font-medium text-slate-300 transition-colors hover:text-white focus-visible:outline-2 focus-visible:outline-emerald-400"
              >
                {item.label}
              </a>
            ))}
          </nav>

          <div className="hidden items-center gap-2.5 md:flex">
            <Link
              to="/demo"
              className="rounded-lg px-3 py-2 text-sm font-medium text-slate-300 transition-colors hover:bg-slate-800/70 hover:text-white focus-visible:outline-2 focus-visible:outline-emerald-400"
            >
              Interactive Demo
            </Link>
            <Link
              to="/login"
              className="rounded-lg border border-slate-700/90 bg-slate-900/70 px-3.5 py-2 text-sm font-medium text-slate-100 transition-colors hover:border-slate-600 hover:bg-slate-800 focus-visible:outline-2 focus-visible:outline-emerald-400"
            >
              Sign In
            </Link>
            <Link
              to="/signup"
              className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-500 px-3.5 py-2 text-sm font-semibold text-slate-950 transition-colors hover:bg-emerald-400 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-400"
            >
              <span>Get Started</span>
              <ArrowRightIcon className="h-4 w-4" />
            </Link>
          </div>

          <button
            type="button"
            onClick={() => setMenuKey(menuOpen ? null : location.key)}
            aria-expanded={menuOpen}
            aria-controls="public-mobile-menu"
            aria-label={menuOpen ? 'Close navigation menu' : 'Open navigation menu'}
            className="inline-flex h-10 w-10 items-center justify-center rounded-lg border border-slate-800 bg-slate-900 text-slate-200 hover:bg-slate-800 focus-visible:outline-2 focus-visible:outline-emerald-400 md:hidden"
          >
            {menuOpen ? <CloseIcon className="h-5 w-5" /> : <MenuIcon className="h-5 w-5" />}
          </button>
        </div>

        {/* Mobile / narrow tablet menu */}
        {menuOpen ? (
          <div
            id="public-mobile-menu"
            className="border-t border-slate-800 bg-slate-950/98 px-4 py-4 shadow-2xl md:hidden"
          >
            <nav className="flex flex-col gap-1" aria-label="Mobile navigation">
              {PUBLIC_NAV_LINKS.map((item) => (
                <a
                  key={item.href}
                  href={item.href}
                  onClick={() => setMenuKey(null)}
                  className="rounded-xl px-3 py-2.5 text-sm font-medium text-slate-200 hover:bg-slate-800/80 hover:text-white focus-visible:outline-2 focus-visible:outline-emerald-400"
                >
                  {item.label}
                </a>
              ))}
              <Link
                to="/demo"
                onClick={() => setMenuKey(null)}
                className="rounded-xl px-3 py-2.5 text-sm font-medium text-emerald-300 hover:bg-slate-800/80 focus-visible:outline-2 focus-visible:outline-emerald-400"
              >
                Try Interactive Demo
              </Link>
            </nav>

            <div className="mt-4 grid grid-cols-2 gap-2.5 border-t border-slate-800 pt-4">
              <Link
                to="/login"
                onClick={() => setMenuKey(null)}
                className="inline-flex min-h-10 items-center justify-center rounded-xl border border-slate-700 bg-slate-900 px-3 text-sm font-medium text-slate-100 hover:bg-slate-800 focus-visible:outline-2 focus-visible:outline-emerald-400"
              >
                Sign In
              </Link>
              <Link
                to="/signup"
                onClick={() => setMenuKey(null)}
                className="inline-flex min-h-10 items-center justify-center rounded-xl bg-emerald-500 px-3 text-sm font-semibold text-slate-950 hover:bg-emerald-400 focus-visible:outline-2 focus-visible:outline-emerald-400"
              >
                Get Started
              </Link>
            </div>
          </div>
        ) : null}
      </header>

      <main id="main-content" className="relative">
        {children}
      </main>

      <footer className="relative border-t border-slate-800/80 bg-slate-950/80">
        <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
          <div className="grid gap-10 md:grid-cols-4">
            <div className="md:col-span-2">
              <Link
                to="/"
                className="inline-flex items-center gap-2.5 rounded-lg focus-visible:outline-2 focus-visible:outline-emerald-400"
              >
                <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-emerald-500/15 text-emerald-400 ring-1 ring-emerald-500/30">
                  <BrandMarkIcon className="h-4.5 w-4.5" />
                </span>
                <span className="text-base font-semibold tracking-tight text-white">VoltNexus</span>
              </Link>
              <p className="mt-3 max-w-md text-sm leading-relaxed text-slate-400">
                EV Battery Lifecycle Intelligence &amp; Circular Energy Platform. Designed for
                strict validation, isolated asset records, and transparent assumptions in Indian
                metric context (en-IN · INR · DD/MM/YYYY).
              </p>
            </div>

            <div>
              <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                Explore
              </h2>
              <ul className="mt-3 space-y-2 text-sm text-slate-400">
                {PUBLIC_NAV_LINKS.map((item) => (
                  <li key={item.href}>
                    <a
                      href={item.href}
                      className="rounded hover:text-emerald-300 focus-visible:outline-2 focus-visible:outline-emerald-400"
                    >
                      {item.label}
                    </a>
                  </li>
                ))}
              </ul>
            </div>

            <div>
              <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                Access
              </h2>
              <ul className="mt-3 space-y-2 text-sm text-slate-400">
                <li>
                  <Link
                    to="/demo"
                    className="rounded hover:text-emerald-300 focus-visible:outline-2 focus-visible:outline-emerald-400"
                  >
                    Interactive Demo
                  </Link>
                </li>
                <li>
                  <Link
                    to="/dashboard"
                    className="rounded hover:text-emerald-300 focus-visible:outline-2 focus-visible:outline-emerald-400"
                  >
                    Dashboard Preview
                  </Link>
                </li>
                <li>
                  <Link
                    to="/login"
                    className="rounded hover:text-emerald-300 focus-visible:outline-2 focus-visible:outline-emerald-400"
                  >
                    Sign In
                  </Link>
                </li>
                <li>
                  <Link
                    to="/signup"
                    className="rounded hover:text-emerald-300 focus-visible:outline-2 focus-visible:outline-emerald-400"
                  >
                    Get Started
                  </Link>
                </li>
              </ul>
            </div>
          </div>

          <div className="mt-10 flex flex-col gap-2 border-t border-slate-800/80 pt-6 text-xs text-slate-500 sm:flex-row sm:items-center sm:justify-between">
            <p>© {CURRENT_YEAR} VoltNexus · Active development build</p>
            <p>
              Sample views use labelled demo data. No trained ML models or fabricated customer
              claims.
            </p>
          </div>
        </div>
      </footer>
    </div>
  )
}
