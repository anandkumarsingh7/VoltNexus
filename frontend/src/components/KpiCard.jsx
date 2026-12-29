import StatusPill from './StatusPill.jsx'

const ACCENT_STYLES = {
  emerald: 'border-emerald-500/20 bg-emerald-500/10 text-emerald-400',
  sky: 'border-sky-500/20 bg-sky-500/10 text-sky-400',
  amber: 'border-amber-500/20 bg-amber-500/10 text-amber-300',
  slate: 'border-slate-700 bg-slate-800/80 text-slate-300',
}

export default function KpiCard({
  icon,
  accent = 'emerald',
  label,
  value,
  subtext,
  progressPct = null,
  progressTone = 'bg-emerald-400',
  demo = true,
}) {
  const iconStyle = ACCENT_STYLES[accent] ?? ACCENT_STYLES.emerald

  return (
    <article className="flex flex-col justify-between rounded-2xl border border-slate-800/90 bg-slate-900/80 p-5 shadow-sm transition-colors hover:border-slate-700">
      <div className="flex items-start justify-between gap-2">
        <div
          className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border ${iconStyle}`}
        >
          {icon}
        </div>
        {demo ? <StatusPill label="Demo" tone="demo" className="px-2 py-0.5 text-[10px]" /> : null}
      </div>

      <div className="mt-4">
        <p className="text-xs font-medium text-slate-400">{label}</p>
        <p className="mt-1 text-2xl font-semibold tracking-tight text-slate-50 tabular-nums sm:text-3xl">
          {value}
        </p>
      </div>

      {progressPct !== null ? (
        <div className="mt-3 h-1.5 w-full overflow-hidden rounded-full bg-slate-800" aria-hidden="true">
          <div
            className={`h-full rounded-full ${progressTone}`}
            style={{ width: `${Math.max(0, Math.min(100, progressPct))}%` }}
          />
        </div>
      ) : null}

      {subtext ? <p className="mt-2.5 text-xs text-slate-400">{subtext}</p> : null}
    </article>
  )
}
