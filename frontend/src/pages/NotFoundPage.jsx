import { Link } from 'react-router'
import EmptyStateCard from '../components/EmptyStateCard.jsx'
import { ArrowRightIcon } from '../components/Icons.jsx'
import PageHeader from '../components/PageHeader.jsx'

export default function NotFoundPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="404"
        title="Page not found"
        description="The requested route does not exist in the VoltNexus frontend."
      />
      <EmptyStateCard
        badgeLabel="Not Found"
        badgeTone="warn"
        title="Return to a valid section"
        description="Use the sidebar navigation, return to the VoltNexus landing page, or open the interactive demo."
        footer={
          <div className="flex flex-wrap items-center gap-4">
            <Link
              to="/"
              className="inline-flex items-center gap-1.5 text-sm font-medium text-emerald-400 hover:text-emerald-300 focus-visible:outline-2 focus-visible:outline-emerald-400"
            >
              <span>Public Home</span>
              <ArrowRightIcon className="h-4 w-4" />
            </Link>
            <Link
              to="/demo"
              className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-300 hover:text-white focus-visible:outline-2 focus-visible:outline-emerald-400"
            >
              <span>Interactive Demo</span>
              <ArrowRightIcon className="h-4 w-4" />
            </Link>
          </div>
        }
      />
    </div>
  )
}
