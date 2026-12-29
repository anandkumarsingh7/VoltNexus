import { Link, useParams } from 'react-router'
import EmptyStateCard from '../components/EmptyStateCard.jsx'
import { ArrowRightIcon, BatteryIcon } from '../components/Icons.jsx'
import PageHeader from '../components/PageHeader.jsx'

const DETAIL_SLOTS = [
  {
    title: 'Asset Metadata & EOL Assumption',
    note: 'Rated specs, chemistry, lifecycle status, and configurable EOL SoH threshold (80% project assumption).',
  },
  {
    title: 'Observed Cycle Degradation Charts',
    note: 'Discharge capacity, observed SoH, internal resistance, and temperature curves after M5/M6 land.',
  },
  {
    title: 'CSV Ingestion History',
    note: 'Per-battery upload audit log with SHA-256 deduplication and strict validation failure details.',
  },
  {
    title: 'SoH & RUL Estimation (Phase 2+)',
    note: 'Unavailable until a dataset is finalized and a model is trained and verified on held-out battery groups.',
  },
]

export default function BatteryDetailPage() {
  const { batteryId } = useParams()

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Battery Detail"
        title={`Battery ${batteryId ?? ''}`}
        description="Placeholder layout for single-asset metadata, observed cycle analytics, and ingestion history."
      />

      <EmptyStateCard
        icon={<BatteryIcon className="h-5 w-5" />}
        badgeLabel="API Pending (M4–M6)"
        badgeTone="neutral"
        title="Asset detail view not connected yet"
        description="Backend endpoints /api/v1/batteries/{id}, /cycles, and /summary will populate this page in upcoming milestones."
        footer={
          <Link
            to="/batteries"
            className="inline-flex items-center gap-1.5 text-sm font-medium text-emerald-400 hover:text-emerald-300 focus-visible:outline-2 focus-visible:outline-emerald-400"
          >
            <span>Return to battery registry</span>
            <ArrowRightIcon className="h-4 w-4" />
          </Link>
        }
      >
        <div className="grid gap-3 sm:grid-cols-2">
          {DETAIL_SLOTS.map((slot) => (
            <div
              key={slot.title}
              className="rounded-xl border border-slate-800 bg-slate-950/60 p-4"
            >
              <h3 className="text-sm font-medium text-slate-200">{slot.title}</h3>
              <p className="mt-1 text-xs leading-relaxed text-slate-400">{slot.note}</p>
            </div>
          ))}
        </div>
      </EmptyStateCard>
    </div>
  )
}
