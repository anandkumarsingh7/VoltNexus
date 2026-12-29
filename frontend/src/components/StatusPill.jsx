const TONE_STYLES = {
  ok: {
    pill: 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300',
    dot: 'bg-emerald-400',
  },
  info: {
    pill: 'border-sky-500/30 bg-sky-500/10 text-sky-300',
    dot: 'bg-sky-400',
  },
  warn: {
    pill: 'border-amber-500/30 bg-amber-500/10 text-amber-300',
    dot: 'bg-amber-400',
  },
  demo: {
    pill: 'border-amber-400/35 bg-amber-500/10 text-amber-200',
    dot: 'bg-amber-300',
  },
  error: {
    pill: 'border-rose-500/30 bg-rose-500/10 text-rose-300',
    dot: 'bg-rose-400',
  },
  neutral: {
    pill: 'border-slate-700 bg-slate-800/80 text-slate-300',
    dot: 'bg-slate-400',
  },
}

export default function StatusPill({ label, tone = 'neutral', className = '' }) {
  const styles = TONE_STYLES[tone] ?? TONE_STYLES.neutral
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium whitespace-nowrap ${styles.pill} ${className}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${styles.dot}`} aria-hidden="true" />
      <span>{label}</span>
    </span>
  )
}
