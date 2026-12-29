import { Link, useParams } from 'react-router'
import { getRoadmapModule } from '../data/roadmap.js'
import EmptyStateCard from '../components/EmptyStateCard.jsx'
import { ArrowRightIcon, NavIcon } from '../components/Icons.jsx'
import PageHeader from '../components/PageHeader.jsx'
import NotFoundPage from './NotFoundPage.jsx'

export default function RoadmapModulePage() {
  const { moduleSlug } = useParams()
  const mod = getRoadmapModule(moduleSlug)

  if (!mod) {
    return <NotFoundPage />
  }

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow={mod.phaseLabel}
        title={mod.title}
        description={mod.summary}
      />

      <EmptyStateCard
        icon={<NavIcon name={mod.icon} className="h-5 w-5" />}
        badgeLabel="Planned · Not Implemented"
        badgeTone="neutral"
        title={`${mod.title} is preserved on the VoltNexus roadmap`}
        description={mod.foundation}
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
        <ul className="grid gap-2.5 sm:grid-cols-2">
          {mod.plannedItems.map((item) => (
            <li
              key={item}
              className="flex items-start gap-2.5 rounded-xl border border-slate-800 bg-slate-950/60 px-3.5 py-3 text-sm text-slate-300"
            >
              <span
                className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-emerald-400/70"
                aria-hidden="true"
              />
              <span>{item}</span>
            </li>
          ))}
        </ul>
      </EmptyStateCard>
    </div>
  )
}
