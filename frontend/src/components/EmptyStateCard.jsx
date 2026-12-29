import StatusPill from './StatusPill.jsx'

export default function EmptyStateCard({
  icon,
  badgeLabel,
  badgeTone = 'neutral',
  title,
  description,
  children,
  footer,
}) {
  return (
    <section className="rounded-2xl border border-slate-800/90 bg-slate-900/75 p-6 shadow-sm sm:p-7">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          {icon ? (
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-slate-800 bg-slate-950/80 text-emerald-400">
              {icon}
            </div>
          ) : null}
          <h2 className="text-lg font-semibold text-slate-100">{title}</h2>
        </div>
        {badgeLabel ? <StatusPill label={badgeLabel} tone={badgeTone} /> : null}
      </div>

      {description ? (
        <p className="mt-3 max-w-3xl text-sm leading-relaxed text-slate-400">
          {description}
        </p>
      ) : null}

      {children ? <div className="mt-5">{children}</div> : null}

      {footer ? (
        <div className="mt-5 border-t border-slate-800/80 pt-4">{footer}</div>
      ) : null}
    </section>
  )
}
