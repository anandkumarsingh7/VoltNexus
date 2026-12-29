import { DEMO_RECENT_ACTIVITY } from '../data/demoData.js'
import {
  ActivityIcon,
  AlertTriangleIcon,
  BatteryIcon,
  CheckCircleIcon,
} from './Icons.jsx'
import StatusPill from './StatusPill.jsx'

function ActivityIconForType({ type }) {
  switch (type) {
    case 'csv_ok':
      return <CheckCircleIcon className="h-4 w-4 text-emerald-400" />
    case 'csv_fail':
      return <AlertTriangleIcon className="h-4 w-4 text-rose-400" />
    case 'eol_flag':
      return <AlertTriangleIcon className="h-4 w-4 text-amber-300" />
    case 'register':
      return <BatteryIcon className="h-4 w-4 text-slate-300" />
    default:
      return <ActivityIcon className="h-4 w-4 text-sky-400" />
  }
}

export default function RecentActivityCard() {
  return (
    <section className="flex flex-col rounded-2xl border border-slate-800/90 bg-slate-900/80">
      <div className="flex items-start justify-between gap-2 border-b border-slate-800/80 p-5">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="text-base font-semibold text-slate-100">Recent Activity</h2>
            <StatusPill label="Demo" tone="demo" className="px-2 py-0.5 text-[10px]" />
          </div>
          <p className="mt-1 text-xs text-slate-400">Sample ingestion and lifecycle events.</p>
        </div>
      </div>

      <ul className="divide-y divide-slate-800/60">
        {DEMO_RECENT_ACTIVITY.map((event) => (
          <li key={event.id} className="flex items-start gap-3 px-5 py-3.5">
            <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-slate-800 bg-slate-950/75">
              <ActivityIconForType type={event.type} />
            </div>
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-xs font-semibold text-slate-100">{event.title}</p>
                <span className="text-[11px] text-slate-500">{event.time}</span>
              </div>
              <p className="mt-0.5 text-xs leading-relaxed text-slate-400">{event.detail}</p>
              <div className="mt-2 flex flex-wrap items-center gap-2">
                <span className="rounded bg-slate-800/80 px-1.5 py-0.5 font-mono text-[10px] text-slate-300">
                  {event.battery_code}
                </span>
                <StatusPill
                  label={event.badge}
                  tone={event.tone}
                  className="px-2 py-0.5 text-[10px]"
                />
              </div>
            </div>
          </li>
        ))}
      </ul>
    </section>
  )
}
