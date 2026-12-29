import { Link } from 'react-router'
import EmptyStateCard from '../components/EmptyStateCard.jsx'
import { ArrowRightIcon, BatteryIcon } from '../components/Icons.jsx'
import PageHeader from '../components/PageHeader.jsx'

const PLANNED_FIELDS = [
  'battery_code (unique per user)',
  'asset_level (cell / module / pack)',
  'chemistry (LFP, NMC, NCA, LMO, LTO, Na-ion, other)',
  'nominal_capacity_ah & nominal_voltage_v',
  'eol_soh_threshold_pct (80% default assumption)',
  'lifecycle_status (soft-archive supported)',
]

export default function BatteriesPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Battery Intelligence"
        title="Battery Registry"
        description="Manage EV cells, modules, and packs isolated strictly to the signed-in user account."
      />

      <EmptyStateCard
        icon={<BatteryIcon className="h-5 w-5" />}
        badgeLabel="API Pending (M4)"
        badgeTone="neutral"
        title="No battery registry endpoints connected yet"
        description="This view is reserved for /api/v1/batteries once Backend Milestone 3 (Authentication) and Milestone 4 (Battery Registry) are implemented. No sample or fabricated batteries are displayed."
        footer={
          <Link
            to="/dashboard"
            className="inline-flex items-center gap-1.5 text-sm font-medium text-emerald-400 hover:text-emerald-300 focus-visible:outline-2 focus-visible:outline-emerald-400"
          >
            <span>Back to platform overview</span>
            <ArrowRightIcon className="h-4 w-4" />
          </Link>
        }
      >
        <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
          {PLANNED_FIELDS.map((field) => (
            <div
              key={field}
              className="rounded-xl border border-slate-800 bg-slate-950/60 px-3.5 py-2.5 font-mono text-xs text-slate-300"
            >
              {field}
            </div>
          ))}
        </div>
      </EmptyStateCard>
    </div>
  )
}
