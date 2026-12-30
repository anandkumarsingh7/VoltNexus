import { Link } from 'react-router'
import LandingPreview from '../components/LandingPreview.jsx'
import {
  ArrowRightIcon,
  BatteryIcon,
  CheckCircleIcon,
  ChevronDownIcon,
  CompassIcon,
  DashboardIcon,
  DatabaseIcon,
  FileTextIcon,
  KeyIcon,
  LayersIcon,
  LockIcon,
  RecycleIcon,
  ShieldIcon,
} from '../components/Icons.jsx'
import StatusPill from '../components/StatusPill.jsx'
import {
  ARCHITECTURE_STACK,
  ENGINEERING_PRINCIPLES,
  FAQ_ITEMS,
  PLATFORM_MODULES,
  SECURITY_CONTROLS,
  WORKFLOW_STEPS,
} from '../data/platformContent.js'
import { useDocumentMeta } from '../hooks/useDocumentMeta.js'

function FeatureIcon({ name, className = 'h-4.5 w-4.5' }) {
  switch (name) {
    case 'lock':
      return <LockIcon className={className} />
    case 'battery':
      return <BatteryIcon className={className} />
    case 'dashboard':
      return <DashboardIcon className={className} />
    case 'layers':
      return <LayersIcon className={className} />
    case 'recycle':
      return <RecycleIcon className={className} />
    case 'compass':
      return <CompassIcon className={className} />
    case 'file':
      return <FileTextIcon className={className} />
    case 'shield':
      return <ShieldIcon className={className} />
    case 'key':
      return <KeyIcon className={className} />
    case 'database':
      return <DatabaseIcon className={className} />
    default:
      return <BatteryIcon className={className} />
  }
}

export default function LandingPage() {
  useDocumentMeta(
    'EV Battery Lifecycle Intelligence & Circular Energy Platform',
    'Built for EV fleet teams and battery engineers: strict cycle-summary CSV validation, isolated asset records, Argon2id session security, and transparent second-life screening.',
  )

  return (
    <div className="divide-y divide-slate-800/70">
      {/* Hero */}
      <section className="mx-auto max-w-7xl px-4 pb-16 pt-12 sm:px-6 sm:pb-20 sm:pt-16 lg:px-8 lg:pb-24 lg:pt-20">
        <div className="grid items-center gap-12 lg:grid-cols-12 lg:gap-10">
          <div className="lg:col-span-6">
            <div className="inline-flex items-center gap-2 rounded-full border border-emerald-500/25 bg-emerald-500/8 px-3 py-1 text-xs font-medium text-emerald-300">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" aria-hidden="true" />
              <span>Industrial EV Battery Lifecycle Platform</span>
            </div>

            <h1 className="mt-5 text-3xl font-semibold tracking-tight text-white sm:text-5xl sm:leading-[1.1]">
              Trace every EV battery from active fleet duty to second-life readiness.
            </h1>

            <p className="mt-5 max-w-xl text-base leading-relaxed text-slate-300 sm:text-lg">
              VoltNexus brings strict cycle-summary data validation, per-user isolated asset
              tracking, and security-first authentication into one platform built on React,
              FastAPI, and PostgreSQL—without fabricated AI metrics or black-box claims.
            </p>

            <div className="mt-8 flex flex-col gap-3 sm:flex-row sm:flex-wrap sm:items-center">
              <Link
                to="/signup"
                className="inline-flex min-h-11 items-center justify-center gap-2 rounded-xl bg-emerald-500 px-5 py-2.5 text-sm font-semibold text-slate-950 transition-colors hover:bg-emerald-400 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-400"
              >
                <span>Get Started</span>
                <ArrowRightIcon className="h-4 w-4" />
              </Link>
              <Link
                to="/demo"
                className="inline-flex min-h-11 items-center justify-center gap-2 rounded-xl border border-slate-700 bg-slate-900/85 px-5 py-2.5 text-sm font-medium text-slate-100 transition-colors hover:border-emerald-500/45 hover:bg-slate-800 focus-visible:outline-2 focus-visible:outline-emerald-400"
              >
                <span>Try Interactive Demo</span>
              </Link>
              <Link
                to="/login"
                className="inline-flex min-h-11 items-center justify-center rounded-xl px-3 py-2.5 text-sm font-medium text-slate-300 transition-colors hover:text-white focus-visible:outline-2 focus-visible:outline-emerald-400"
              >
                Sign In
              </Link>
            </div>

            <dl className="mt-9 grid grid-cols-2 gap-x-6 gap-y-4 border-t border-slate-800/80 pt-6 text-xs sm:grid-cols-3">
              <div>
                <dt className="text-slate-500">Asset Scope</dt>
                <dd className="mt-1 font-medium text-slate-200">Cell, module &amp; pack</dd>
              </div>
              <div>
                <dt className="text-slate-500">EOL Baseline</dt>
                <dd className="mt-1 font-medium text-slate-200">80% configurable</dd>
              </div>
              <div className="col-span-2 sm:col-span-1">
                <dt className="text-slate-500">Indian Context</dt>
                <dd className="mt-1 font-medium text-slate-200">en-IN · Metric · ₹</dd>
              </div>
            </dl>
          </div>

          <div className="lg:col-span-6">
            <LandingPreview />
          </div>
        </div>
      </section>

      {/* Engineering Principles Strip (Honest alternative to fake logos) */}
      <section
        id="platform"
        aria-labelledby="principles-heading"
        className="scroll-mt-20 bg-slate-950/55"
      >
        <div className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8">
          <div className="max-w-2xl">
            <p className="text-xs font-semibold uppercase tracking-wider text-emerald-400">
              Built for operational rigor
            </p>
            <h2
              id="principles-heading"
              className="mt-2 text-2xl font-semibold tracking-tight text-white sm:text-3xl"
            >
              Engineering guarantees you can verify in code.
            </h2>
          </div>

          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            {ENGINEERING_PRINCIPLES.map((item) => (
              <div
                key={item.title}
                className="rounded-2xl border border-slate-800/85 bg-slate-900/55 p-4"
              >
                <p className="font-mono text-[10px] font-semibold uppercase tracking-wider text-emerald-400">
                  {item.label}
                </p>
                <h3 className="mt-2 text-sm font-semibold text-white">{item.title}</h3>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-400">{item.detail}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 3-Step Workflow */}
      <section id="workflow" aria-labelledby="workflow-heading" className="scroll-mt-20">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8 lg:py-20">
          <div className="max-w-2xl">
            <p className="text-xs font-semibold uppercase tracking-wider text-emerald-400">
              Operational workflow
            </p>
            <h2
              id="workflow-heading"
              className="mt-2 text-2xl font-semibold tracking-tight text-white sm:text-3xl"
            >
              Clean data foundations before analytics.
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-slate-400 sm:text-base">
              Battery intelligence fails when unvalidated spreadsheets mix units, duplicate cycles,
              or silently drop rows. VoltNexus enforces integrity at every stage.
            </p>
          </div>

          <div className="mt-10 grid gap-5 md:grid-cols-3">
            {WORKFLOW_STEPS.map((item) => (
              <article
                key={item.step}
                className="flex flex-col justify-between rounded-2xl border border-slate-800/90 bg-slate-900/65 p-6"
              >
                <div>
                  <span className="inline-flex h-8 min-w-8 items-center justify-center rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-2 font-mono text-xs font-semibold text-emerald-300 tabular-nums">
                    {item.step}
                  </span>
                  <h3 className="mt-4 text-lg font-semibold text-white">{item.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-slate-300">{item.summary}</p>
                </div>
                <p className="mt-5 border-t border-slate-800/80 pt-3 font-mono text-[11px] text-slate-400">
                  {item.meta}
                </p>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* Modules & Honest Capability Matrix */}
      <section id="modules" aria-labelledby="modules-heading" className="scroll-mt-20 bg-slate-950/55">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8 lg:py-20">
          <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
            <div className="max-w-2xl">
              <p className="text-xs font-semibold uppercase tracking-wider text-emerald-400">
                Complete platform scope
              </p>
              <h2
                id="modules-heading"
                className="mt-2 text-2xl font-semibold tracking-tight text-white sm:text-3xl"
              >
                Seven modules, honest implementation status.
              </h2>
              <p className="mt-3 text-sm leading-relaxed text-slate-400 sm:text-base">
                Every capability below is labelled accurately by delivery state so technical
                reviewers can distinguish live code from interactive demo views and future roadmap
                phases.
              </p>
            </div>
            <Link
              to="/demo"
              className="inline-flex shrink-0 items-center gap-1.5 text-sm font-medium text-emerald-400 hover:text-emerald-300 focus-visible:outline-2 focus-visible:outline-emerald-400"
            >
              <span>Inspect interactive demo</span>
              <ArrowRightIcon className="h-4 w-4" />
            </Link>
          </div>

          <div className="mt-10 grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
            {PLATFORM_MODULES.map((mod) => (
              <article
                key={mod.slug}
                className="flex flex-col justify-between rounded-2xl border border-slate-800/90 bg-slate-900/70 p-5 transition-colors hover:border-slate-700"
              >
                <div>
                  <div className="flex items-start justify-between gap-3">
                    <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-slate-800 bg-slate-950/80 text-emerald-400">
                      <FeatureIcon name={mod.icon} />
                    </span>
                    <StatusPill
                      label={mod.status}
                      tone={mod.tone}
                      className="px-2 py-0.5 text-[10px]"
                    />
                  </div>
                  <h3 className="mt-4 text-base font-semibold text-white">{mod.name}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-slate-300">{mod.description}</p>
                  <p className="mt-3 text-xs leading-relaxed text-slate-400">{mod.note}</p>
                </div>

                <Link
                  to={mod.link}
                  className="mt-5 inline-flex items-center gap-1.5 text-xs font-medium text-emerald-400 hover:text-emerald-300 focus-visible:outline-2 focus-visible:outline-emerald-400"
                >
                  <span>{mod.linkLabel}</span>
                  <ArrowRightIcon className="h-3.5 w-3.5" />
                </Link>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* Security & Architecture */}
      <section id="security" aria-labelledby="security-heading" className="scroll-mt-20">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8 lg:py-20">
          <div className="grid gap-10 lg:grid-cols-12">
            <div className="lg:col-span-5">
              <p className="text-xs font-semibold uppercase tracking-wider text-emerald-400">
                Security &amp; architecture
              </p>
              <h2
                id="security-heading"
                className="mt-2 text-2xl font-semibold tracking-tight text-white sm:text-3xl"
              >
                Production-minded foundations, zero unnecessary bloat.
              </h2>
              <p className="mt-3 text-sm leading-relaxed text-slate-400 sm:text-base">
                VoltNexus runs as a clean modular monolith on React, FastAPI, and PostgreSQL—no
                hidden ORMs, no hardcoded secrets, and automated tests running strictly against an
                isolated test database.
              </p>

              <dl className="mt-6 divide-y divide-slate-800/80 rounded-2xl border border-slate-800/90 bg-slate-900/60">
                {ARCHITECTURE_STACK.map((row) => (
                  <div
                    key={row.layer}
                    className="grid gap-1 px-4 py-3 text-xs sm:grid-cols-3 sm:items-center"
                  >
                    <dt className="font-semibold text-slate-200">{row.layer}</dt>
                    <dd className="text-slate-400 sm:col-span-2">{row.tech}</dd>
                  </div>
                ))}
              </dl>
            </div>

            <div className="grid gap-4 sm:grid-cols-2 lg:col-span-7">
              {SECURITY_CONTROLS.map((ctrl) => (
                <article
                  key={ctrl.title}
                  className="rounded-2xl border border-slate-800/90 bg-slate-900/65 p-5"
                >
                  <span className="flex h-9 w-9 items-center justify-center rounded-xl border border-emerald-500/25 bg-emerald-500/10 text-emerald-400">
                    <FeatureIcon name={ctrl.icon} />
                  </span>
                  <h3 className="mt-4 text-sm font-semibold text-white">{ctrl.title}</h3>
                  <p className="mt-2 text-xs leading-relaxed text-slate-300">{ctrl.detail}</p>
                </article>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Interactive Demo CTA */}
      <section aria-labelledby="demo-cta-heading" className="bg-slate-950/55">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
          <div className="relative overflow-hidden rounded-3xl border border-emerald-500/25 bg-slate-900/90 p-8 sm:p-10">
            <div
              className="pointer-events-none absolute -right-24 -top-24 h-72 w-72 rounded-full bg-emerald-500/12 blur-3xl"
              aria-hidden="true"
            />
            <div className="relative flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
              <div className="max-w-2xl">
                <StatusPill label="No Sign-Up Required" tone="ok" className="px-2.5 py-0.5 text-[11px]" />
                <h2
                  id="demo-cta-heading"
                  className="mt-4 text-2xl font-semibold tracking-tight text-white sm:text-3xl"
                >
                  Explore the interactive demo workspace.
                </h2>
                <p className="mt-2 text-sm leading-relaxed text-slate-300 sm:text-base">
                  Review degradation curves, lifecycle and chemistry breakdowns, searchable fleet
                  rows, and live backend health probes—using strictly labelled sample data designed
                  for Tech Expo walkthroughs and evaluations.
                </p>
              </div>
              <div className="flex flex-col gap-3 sm:flex-row sm:shrink-0">
                <Link
                  to="/demo"
                  className="inline-flex min-h-11 items-center justify-center gap-2 rounded-xl bg-emerald-500 px-5 py-2.5 text-sm font-semibold text-slate-950 transition-colors hover:bg-emerald-400 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-400"
                >
                  <span>Launch Demo</span>
                  <ArrowRightIcon className="h-4 w-4" />
                </Link>
                <Link
                  to="/signup"
                  className="inline-flex min-h-11 items-center justify-center rounded-xl border border-slate-700 bg-slate-950/70 px-5 py-2.5 text-sm font-medium text-slate-100 transition-colors hover:border-slate-600 hover:bg-slate-800 focus-visible:outline-2 focus-visible:outline-emerald-400"
                >
                  Get Started
                </Link>
              </div>
            </div>
            <div className="relative mt-6 flex flex-wrap gap-x-6 gap-y-2 border-t border-slate-800/80 pt-5 text-xs text-slate-400">
              <span className="inline-flex items-center gap-1.5">
                <CheckCircleIcon className="h-3.5 w-3.5 text-emerald-400" />
                <span>12 clearly labelled sample assets</span>
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircleIcon className="h-3.5 w-3.5 text-emerald-400" />
                <span>Live /health &amp; /health/ready probes</span>
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircleIcon className="h-3.5 w-3.5 text-emerald-400" />
                <span>Desktop, tablet &amp; mobile responsive</span>
              </span>
            </div>
          </div>
        </div>
      </section>

      {/* Transparent Assumptions & FAQ */}
      <section id="faq" aria-labelledby="faq-heading" className="scroll-mt-20">
        <div className="mx-auto max-w-4xl px-4 py-16 sm:px-6 lg:px-8 lg:py-20">
          <div className="text-center">
            <p className="text-xs font-semibold uppercase tracking-wider text-emerald-400">
              Transparency &amp; FAQ
            </p>
            <h2
              id="faq-heading"
              className="mt-2 text-2xl font-semibold tracking-tight text-white sm:text-3xl"
            >
              Clear answers, explicit assumptions.
            </h2>
          </div>

          <div className="mt-10 space-y-3">
            {FAQ_ITEMS.map((item) => (
              <details
                key={item.question}
                className="group rounded-2xl border border-slate-800/90 bg-slate-900/65 open:border-slate-700"
              >
                <summary className="flex cursor-pointer list-none items-center justify-between gap-4 rounded-2xl px-5 py-4 text-left text-sm font-semibold text-slate-100 focus-visible:outline-2 focus-visible:outline-emerald-400 [&::-webkit-details-marker]:hidden">
                  <span>{item.question}</span>
                  <ChevronDownIcon className="h-4 w-4 shrink-0 text-slate-400 transition-transform duration-200 group-open:rotate-180" />
                </summary>
                <p className="border-t border-slate-800/70 px-5 py-4 text-sm leading-relaxed text-slate-300">
                  {item.answer}
                </p>
              </details>
            ))}
          </div>
        </div>
      </section>
    </div>
  )
}
