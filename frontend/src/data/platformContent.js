export const PUBLIC_NAV_LINKS = [
  { label: 'Platform', href: '/#platform' },
  { label: 'Workflow', href: '/#workflow' },
  { label: 'Modules', href: '/#modules' },
  { label: 'Security', href: '/#security' },
  { label: 'FAQ', href: '/#faq' },
]

export const ENGINEERING_PRINCIPLES = [
  {
    label: 'Data Isolation',
    title: 'Per-user ownership boundary',
    detail: 'Every battery, cycle summary, ingestion job, and session is scoped strictly to owner_id.',
  },
  {
    label: 'Validation',
    title: 'Strict transactional CSV ingest',
    detail: 'Invalid uploads roll back atomically with row-level error summaries and SHA-256 deduplication.',
  },
  {
    label: 'Authentication',
    title: 'Argon2id & rotating sessions',
    detail: 'Short-lived in-memory access JWTs paired with opaque HttpOnly refresh cookies and replay detection.',
  },
  {
    label: 'Assumptions',
    title: 'Transparent EOL thresholds',
    detail: 'Default 80% EOL SoH is explicitly configurable per asset—not presented as a universal safety standard.',
  },
  {
    label: 'Integrity',
    title: 'Observed data before ML',
    detail: 'Zero fabricated model accuracy metrics or placeholder predictions anywhere in the platform.',
  },
]

export const WORKFLOW_STEPS = [
  {
    step: '01',
    title: 'Register battery assets',
    summary:
      'Catalog EV cells, modules, or packs with rated capacity (Ah), nominal voltage (V), energy (kWh), chemistry, and a configurable EOL SoH assumption.',
    meta: 'Scope: cell · module · pack · LFP / NMC / NCA / LMO / LTO / Na-ion',
  },
  {
    step: '02',
    title: 'Validate & ingest cycle CSVs',
    summary:
      'Upload one-battery-per-CSV cycle summaries. Strict schema, physical range, and SHA-256 duplicate checks run atomically—any bad row rolls back the batch.',
    meta: 'Format: cycle_summary v1.0 · max 10 MB / 1,00,000 rows (configurable)',
  },
  {
    step: '03',
    title: 'Monitor health & lifecycle readiness',
    summary:
      'Inspect observed State of Health, capacity retention, and thermal progression across cycles to guide maintenance review and future second-life screening.',
    meta: 'Units: metric (Ah, V, kWh, °C, Ω) · en-IN formatting · DD/MM/YYYY',
  },
]

export const PLATFORM_MODULES = [
  {
    slug: 'user-authentication',
    name: 'User Authentication',
    icon: 'lock',
    status: 'Backend Ready · UI Step 2C',
    tone: 'ok',
    description:
      'Argon2id password hashing, 6-digit email OTP verification and password reset, rotating opaque refresh sessions with replay detection, per-device session revocation, and CSRF protection.',
    note: 'Tested on isolated voltnexus_test_db. Real SMTP relay delivery and frontend auth screens connect in Step 2C.',
    link: '/login',
    linkLabel: 'View auth handoff',
  },
  {
    slug: 'battery-intelligence',
    name: 'Battery Intelligence',
    icon: 'battery',
    status: 'Demo Preview · API M4–M5',
    tone: 'demo',
    description:
      'Structured battery registry, soft-archive lifecycle states, strict cycle-summary CSV ingestion, and observed capacity, voltage, resistance, and temperature curves.',
    note: 'SoH/RUL machine-learning models are not trained yet. NASA PCoE remains an unfinalized candidate dataset.',
    link: '/demo',
    linkLabel: 'Open demo preview',
  },
  {
    slug: 'fleet-intelligence',
    name: 'Fleet Intelligence',
    icon: 'dashboard',
    status: 'Demo Preview · API M6',
    tone: 'demo',
    description:
      'Cross-asset lifecycle status counts, chemistry distribution, EOL assumption gap tracking, searchable asset inventory, and fleet degradation comparisons.',
    note: 'Current charts and 12 sample assets on /demo use illustrative data only.',
    link: '/demo',
    linkLabel: 'Explore fleet demo',
  },
  {
    slug: 'digital-twin',
    name: 'Digital Twin',
    icon: 'layers',
    status: 'Roadmap · Phase 2+',
    tone: 'neutral',
    description:
      'Unified per-asset virtual state profile combining rated specifications, observed cycle curves, future high-frequency telemetry, and auditable lifecycle events.',
    note: 'Planned roadmap module built on the batteries and cycle_summaries core.',
    link: '/roadmap/digital-twin',
    linkLabel: 'View module plan',
  },
  {
    slug: 'second-life-engine',
    name: 'Second-Life Engine',
    icon: 'recycle',
    status: 'Roadmap · Phase 2+',
    tone: 'neutral',
    description:
      'Rule-based suitability screening and grading for stationary energy storage and secondary deployment using each asset’s configured EOL SoH threshold.',
    note: '80% default EOL SoH is a configurable project assumption, not a universal battery safety standard.',
    link: '/roadmap/second-life-engine',
    linkLabel: 'View module plan',
  },
  {
    slug: 'circular-optimizer',
    name: 'Circular Optimizer',
    icon: 'compass',
    status: 'Roadmap · Phase 2+',
    tone: 'neutral',
    description:
      'Decision support across reuse, refurbishment, and recycling pathways with lifecycle transition audit logs and transparent evaluation criteria.',
    note: 'No fabricated INR savings, carbon credits, or recycling yield claims.',
    link: '/roadmap/circular-optimizer',
    linkLabel: 'View module plan',
  },
  {
    slug: 'reports-and-insights',
    name: 'Reports & Insights',
    icon: 'file',
    status: 'Roadmap · Phase 2+',
    tone: 'neutral',
    description:
      'Read-only observed fleet summaries expanding into structured CSV/PDF exports with spreadsheet formula-injection neutralization and ingestion error reports.',
    note: 'Reports remain grounded strictly in observed database records.',
    link: '/roadmap/reports-and-insights',
    linkLabel: 'View module plan',
  },
]

export const SECURITY_CONTROLS = [
  {
    icon: 'shield',
    title: 'Atomic OTP & anti-enumeration',
    detail:
      '6-digit OTPs are stored as keyed HMAC-SHA256 digests bound to user ID and purpose, issued under PostgreSQL row locks (FOR UPDATE) with clock_timestamp() cooldown enforcement and identical 202 responses.',
  },
  {
    icon: 'key',
    title: 'Token rotation & replay defense',
    detail:
      'Access JWTs stay in memory (15 min) with token_version validation. Opaque 48-byte refresh cookies are SHA-256 hashed in PostgreSQL; replaying a rotated token revokes every active session for the user.',
  },
  {
    icon: 'lock',
    title: 'CSRF, CORS & rate limiting',
    detail:
      'Cookie endpoints verify SameSite=Lax, Origin/Referer allowlists, and custom X-VoltNexus-CSRF headers. Per-route sliding-window rate limiters protect login, signup, refresh, OTP, and password endpoints.',
  },
  {
    icon: 'database',
    title: 'Strict PostgreSQL architecture',
    detail:
      'Built on FastAPI + psycopg 3 with pooled connections, numbered transactional SQL migrations, CHECK constraints, ON DELETE RESTRICT on measurement history, and parameterized queries throughout.',
  },
]

export const ARCHITECTURE_STACK = [
  { layer: 'Frontend', tech: 'React 19 · Vite 8 · Tailwind CSS 4 · React Router 8' },
  { layer: 'Backend API', tech: 'FastAPI · Python 3.14 · Versioned /api/v1/ contracts' },
  { layer: 'Database', tech: 'PostgreSQL 18 · psycopg 3 · psycopg_pool · SQL migrations' },
  { layer: 'Auth & Security', tech: 'Argon2id · HS256 JWT · HttpOnly refresh cookies · HMAC OTP' },
  { layer: 'Email Delivery', tech: 'Provider-agnostic stdlib SMTP (STARTTLS / SSL)' },
  { layer: 'Units & Locale', tech: 'Metric (Ah, V, kWh, °C, Ω) · en-IN · INR (₹) · DD/MM/YYYY' },
]

export const FAQ_ITEMS = [
  {
    question: 'Are SoH or RUL machine-learning predictions live today?',
    answer:
      'No. VoltNexus deliberately avoids fabricating model metrics or displaying mock predictions as live intelligence. The platform focuses first on secure authentication, asset registry design, and strict cycle-summary ingestion. ML modeling and held-out evaluation will be added only after a validated dataset schema is finalized.',
  },
  {
    question: 'What does the 80% EOL SoH threshold mean?',
    answer:
      'The 80% State of Health (SoH) threshold is a configurable default project assumption used to organize review and future second-life screening workflows. It is not a universal battery safety, warranty, or regulatory standard—every battery record stores its own editable threshold.',
  },
  {
    question: 'Is the NASA PCoE battery dataset finalized?',
    answer:
      'Not yet. NASA PCoE remains the initial candidate dataset for future validation and ML experimentation, pending schema verification, licensing review, and suitability checks.',
  },
  {
    question: 'What is live right now vs. planned?',
    answer:
      'Live today: backend /health and /health/ready probes, the complete Step 2A authentication backend (verified by 129 automated tests on isolated voltnexus_test_db), and this public website plus the interactive /demo dashboard preview. Pending next: Step 2C frontend auth screens and live SMTP relay testing, followed by Battery Registry (M4), strict CSV Ingestion (M5), and Live Fleet Overview (M6).',
  },
  {
    question: 'How does the interactive demo handle data?',
    answer:
      'The /demo workspace uses clearly labelled illustrative sample data covering 12 EV packs, modules, and cells so visitors can inspect charts, search, filters, and layout behavior without creating an account. It never mixes demo records into real user accounts or PostgreSQL tables.',
  },
  {
    question: 'How is user and battery data isolated?',
    answer:
      'Every domain table scopes records to owner_id = current_user.id. Cross-user lookups return 404 Not Found rather than confirming record existence. Admin roles and multi-org sharing are intentionally deferred beyond Phase 1 MVP.',
  },
]
