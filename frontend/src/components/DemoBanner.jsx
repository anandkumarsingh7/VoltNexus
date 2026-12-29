import { AlertTriangleIcon } from './Icons.jsx'
import StatusPill from './StatusPill.jsx'

export default function DemoBanner() {
  return (
    <div
      role="note"
      className="flex flex-col gap-2 rounded-2xl border border-amber-500/30 bg-amber-500/8 px-4 py-3 text-xs leading-relaxed text-amber-100 sm:flex-row sm:items-center sm:justify-between"
    >
      <div className="flex items-start gap-2.5 sm:items-center">
        <AlertTriangleIcon className="mt-0.5 h-4 w-4 shrink-0 text-amber-300 sm:mt-0" />
        <p>
          <span className="font-semibold text-amber-200">Demo Data Preview:</span>{' '}
          KPI cards, battery health charts, fleet rows, and recent activity use{' '}
          <span className="font-medium">illustrative sample data only</span>—not live
          PostgreSQL records or ML predictions. API &amp; DB health pills below remain live.
        </p>
      </div>
      <StatusPill label="Demo Data" tone="demo" className="self-start sm:self-center" />
    </div>
  )
}
