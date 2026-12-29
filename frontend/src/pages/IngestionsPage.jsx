import { Link } from 'react-router'
import EmptyStateCard from '../components/EmptyStateCard.jsx'
import { ArrowRightIcon, UploadIcon } from '../components/Icons.jsx'
import PageHeader from '../components/PageHeader.jsx'

const INGESTION_RULES = [
  { label: 'Scope', value: 'One battery per CSV upload' },
  { label: 'Phase 1 dataset type', value: 'cycle_summary only (telemetry deferred)' },
  { label: 'Validation mode', value: 'Strict default — atomic rollback on any error' },
  { label: 'Duplicate protection', value: 'SHA-256 check blocks duplicate accepted files' },
  { label: 'Size / row limits', value: '10 MB / 100,000 rows (configurable)' },
  { label: 'Candidate dataset', value: 'NASA PCoE (not finalized or validated yet)' },
]

export default function IngestionsPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Battery Intelligence"
        title="CSV Ingestions"
        description="Strict cycle-summary CSV ingestion pipeline and upload audit history."
      />

      <EmptyStateCard
        icon={<UploadIcon className="h-5 w-5" />}
        badgeLabel="API Pending (M5)"
        badgeTone="neutral"
        title="Upload endpoint not connected yet"
        description="File upload and validation error inspection will connect to /api/v1/batteries/{id}/ingestions and /api/v1/ingestions once Backend Milestone 5 is complete."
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
        <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {INGESTION_RULES.map((rule) => (
            <div
              key={rule.label}
              className="rounded-xl border border-slate-800 bg-slate-950/60 p-3.5"
            >
              <dt className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                {rule.label}
              </dt>
              <dd className="mt-1 text-sm text-slate-200">{rule.value}</dd>
            </div>
          ))}
        </dl>
      </EmptyStateCard>
    </div>
  )
}
