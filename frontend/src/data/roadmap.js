export const CORE_NAV_ITEMS = [
  { label: 'Overview', to: '/dashboard', icon: 'dashboard' },
  { label: 'Batteries', to: '/batteries', icon: 'battery', badge: 'M4' },
  { label: 'CSV Ingestions', to: '/ingestions', icon: 'upload', badge: 'M5' },
]

export const ROADMAP_MODULES = [
  {
    slug: 'digital-twin',
    title: 'Digital Twin',
    shortLabel: 'Digital Twin',
    icon: 'layers',
    phaseLabel: 'Phase 2+ Roadmap',
    summary:
      'Virtual representation of each battery asset combining specs, lifecycle history, observed cycle curves, and future aging or thermal state modeling.',
    foundation: 'Depends on the batteries registry (M4) and cycle-summary storage (M5).',
    plannedItems: [
      'Unified per-asset virtual state profile',
      'Synchronized cycle and future high-frequency telemetry views',
      'Auditable lifecycle event timeline (deferred lifecycle_events table)',
      'Scenario and degradation simulation views after ML validation',
    ],
  },
  {
    slug: 'second-life-engine',
    title: 'Second-Life Engine',
    shortLabel: 'Second-Life Engine',
    icon: 'recycle',
    phaseLabel: 'Phase 2+ Roadmap',
    summary:
      'Suitability screening and grading of aging EV batteries for stationary energy storage and secondary applications.',
    foundation:
      'Uses the configurable EOL SoH threshold on each battery (80% default project assumption, not a universal safety standard).',
    plannedItems: [
      'Chemistry-aware eligibility thresholds and grading rules',
      'Observed SoH and degradation-rate screening checks',
      'Clear separation of rule-based outputs from future ML predictions',
      'Repurposing readiness summaries with stated assumptions',
    ],
  },
  {
    slug: 'circular-optimizer',
    title: 'Circular Optimizer',
    shortLabel: 'Circular Optimizer',
    icon: 'compass',
    phaseLabel: 'Phase 2+ Roadmap',
    summary:
      'Decision support across reuse, refurbishment, and recycling pathways for end-of-life EV battery assets.',
    foundation: 'Builds on batteries.lifecycle_status and future lifecycle_events audit tracking.',
    plannedItems: [
      'Reuse vs. refurbish vs. recycle pathway recommendations',
      'Lifecycle status transition audit trail',
      'Material recovery and sustainability tracking structure',
      'Configurable evaluation criteria without fabricated savings claims',
    ],
  },
  {
    slug: 'reports-and-insights',
    title: 'Reports & Insights',
    shortLabel: 'Reports & Insights',
    icon: 'file',
    phaseLabel: 'Phase 2+ Roadmap',
    summary:
      'Structured summaries and exportable reports covering battery health, fleet status, second-life screening, and circular pathways.',
    foundation: 'Basic read-only dashboard views start in Phase 1B M6; exports come later.',
    plannedItems: [
      'Per-battery and per-user fleet health summary exports (CSV / PDF)',
      'Spreadsheet formula-injection neutralization for exported CSVs',
      'Validation error reports for CSV ingestion audits',
      'Evidence-backed insight summaries tied strictly to observed data',
    ],
  },
]

export function getRoadmapModule(slug) {
  return ROADMAP_MODULES.find((item) => item.slug === slug) ?? null
}
