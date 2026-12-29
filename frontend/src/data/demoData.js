// Illustrative demo data for Phase 2 Milestone 2 Dashboard UI.
// Clearly labelled as DEMO DATA in the UI. Never represents live PostgreSQL
// records, real EV fleet measurements, NASA PCoE results, or ML predictions.
// Replace this module with real /api/v1/* API calls once Backend M3-M6 land.

export const DEFAULT_EOL_ASSUMPTION_PCT = 80

export const DEMO_FLEET_ASSETS = [
  {
    id: 'demo-vn-ev-001',
    battery_code: 'VN-EV-001',
    model_name: 'NMC811-75kWh',
    asset_level: 'pack',
    chemistry: 'NMC',
    cycles: 420,
    nominal_capacity_ah: 180,
    soh_observed_pct: 94.2,
    avg_temp_c: 27.4,
    eol_soh_threshold_pct: DEFAULT_EOL_ASSUMPTION_PCT,
    lifecycle_status: 'active',
  },
  {
    id: 'demo-vn-ev-004',
    battery_code: 'VN-EV-004',
    model_name: 'LFP-Blade-60kWh',
    asset_level: 'pack',
    chemistry: 'LFP',
    cycles: 610,
    nominal_capacity_ah: 165,
    soh_observed_pct: 95.8,
    avg_temp_c: 25.9,
    eol_soh_threshold_pct: DEFAULT_EOL_ASSUMPTION_PCT,
    lifecycle_status: 'active',
  },
  {
    id: 'demo-vn-ev-007',
    battery_code: 'VN-EV-007',
    model_name: 'NMC622-64kWh',
    asset_level: 'pack',
    chemistry: 'NMC',
    cycles: 1180,
    nominal_capacity_ah: 155,
    soh_observed_pct: 73.8,
    avg_temp_c: 34.6,
    eol_soh_threshold_pct: DEFAULT_EOL_ASSUMPTION_PCT,
    lifecycle_status: 'second_life',
  },
  {
    id: 'demo-vn-ev-011',
    battery_code: 'VN-EV-011',
    model_name: 'NCA-LongRange-82kWh',
    asset_level: 'pack',
    chemistry: 'NCA',
    cycles: 530,
    nominal_capacity_ah: 190,
    soh_observed_pct: 91.5,
    avg_temp_c: 29.1,
    eol_soh_threshold_pct: DEFAULT_EOL_ASSUMPTION_PCT,
    lifecycle_status: 'active',
  },
  {
    id: 'demo-vn-ev-014',
    battery_code: 'VN-EV-014',
    model_name: 'NMC811-75kWh',
    asset_level: 'pack',
    chemistry: 'NMC',
    cycles: 860,
    nominal_capacity_ah: 175,
    soh_observed_pct: 86.4,
    avg_temp_c: 31.2,
    eol_soh_threshold_pct: DEFAULT_EOL_ASSUMPTION_PCT,
    lifecycle_status: 'active',
  },
  {
    id: 'demo-vn-ev-018',
    battery_code: 'VN-EV-018',
    model_name: 'LFP-Station-50kWh',
    asset_level: 'pack',
    chemistry: 'LFP',
    cycles: 940,
    nominal_capacity_ah: 150,
    soh_observed_pct: 90.6,
    avg_temp_c: 26.8,
    eol_soh_threshold_pct: DEFAULT_EOL_ASSUMPTION_PCT,
    lifecycle_status: 'active',
  },
  {
    id: 'demo-vn-ev-022',
    battery_code: 'VN-EV-022',
    model_name: 'LFP-Blade-60kWh',
    asset_level: 'pack',
    chemistry: 'LFP',
    cycles: 1120,
    nominal_capacity_ah: 165,
    soh_observed_pct: 91.8,
    avg_temp_c: 27.1,
    eol_soh_threshold_pct: DEFAULT_EOL_ASSUMPTION_PCT,
    lifecycle_status: 'active',
  },
  {
    id: 'demo-vn-mod-031',
    battery_code: 'VN-MOD-031',
    model_name: 'NMC622-Mod-12S',
    asset_level: 'module',
    chemistry: 'NMC',
    cycles: 990,
    nominal_capacity_ah: 62,
    soh_observed_pct: 82.1,
    avg_temp_c: 32.0,
    eol_soh_threshold_pct: DEFAULT_EOL_ASSUMPTION_PCT,
    lifecycle_status: 'active',
  },
  {
    id: 'demo-vn-mod-035',
    battery_code: 'VN-MOD-035',
    model_name: 'LFP-Mod-16S',
    asset_level: 'module',
    chemistry: 'LFP',
    cycles: 1290,
    nominal_capacity_ah: 100,
    soh_observed_pct: 77.4,
    avg_temp_c: 30.8,
    eol_soh_threshold_pct: DEFAULT_EOL_ASSUMPTION_PCT,
    lifecycle_status: 'second_life',
  },
  {
    id: 'demo-vn-cell-042',
    battery_code: 'VN-CELL-042',
    model_name: 'NMC-18650-Lab',
    asset_level: 'cell',
    chemistry: 'NMC',
    cycles: 740,
    nominal_capacity_ah: 3.0,
    soh_observed_pct: 88.9,
    avg_temp_c: 24.5,
    eol_soh_threshold_pct: DEFAULT_EOL_ASSUMPTION_PCT,
    lifecycle_status: 'active',
  },
  {
    id: 'demo-vn-ev-048',
    battery_code: 'VN-EV-048',
    model_name: 'NMC532-Fleet-55kWh',
    asset_level: 'pack',
    chemistry: 'NMC',
    cycles: 1410,
    nominal_capacity_ah: 140,
    soh_observed_pct: 69.2,
    avg_temp_c: 36.4,
    eol_soh_threshold_pct: DEFAULT_EOL_ASSUMPTION_PCT,
    lifecycle_status: 'retired',
  },
  {
    id: 'demo-vn-ev-051',
    battery_code: 'VN-EV-051',
    model_name: 'NCA-Legacy-70kWh',
    asset_level: 'pack',
    chemistry: 'NCA',
    cycles: 810,
    nominal_capacity_ah: 168,
    soh_observed_pct: 81.3,
    avg_temp_c: 30.2,
    eol_soh_threshold_pct: DEFAULT_EOL_ASSUMPTION_PCT,
    lifecycle_status: 'archived',
  },
]

export const DEMO_SERIES_META = [
  { key: 'fleet_avg', label: 'Fleet Avg', color: '#10b981' },
  { key: 'vn_ev_022', label: 'VN-EV-022 (LFP)', color: '#38bdf8' },
  { key: 'vn_ev_014', label: 'VN-EV-014 (NMC)', color: '#a78bfa' },
  { key: 'vn_ev_007', label: 'VN-EV-007 (NMC)', color: '#f59e0b' },
]

export const DEMO_CYCLE_SERIES = [
  { cycle: 0, fleet_avg_soh: 100.0, vn_ev_022_soh: 100.0, vn_ev_014_soh: 100.0, vn_ev_007_soh: 100.0, fleet_avg_cap: 165.0, vn_ev_022_cap: 165.0, vn_ev_014_cap: 175.0, vn_ev_007_cap: 155.0, fleet_avg_temp: 24.5, vn_ev_022_temp: 23.8, vn_ev_014_temp: 24.9, vn_ev_007_temp: 26.2 },
  { cycle: 100, fleet_avg_soh: 98.4, vn_ev_022_soh: 99.1, vn_ev_014_soh: 98.2, vn_ev_007_soh: 97.1, fleet_avg_cap: 162.4, vn_ev_022_cap: 163.5, vn_ev_014_cap: 171.9, vn_ev_007_cap: 150.5, fleet_avg_temp: 25.1, vn_ev_022_temp: 24.2, vn_ev_014_temp: 25.6, vn_ev_007_temp: 27.1 },
  { cycle: 200, fleet_avg_soh: 96.9, vn_ev_022_soh: 98.2, vn_ev_014_soh: 96.6, vn_ev_007_soh: 94.3, fleet_avg_cap: 159.9, vn_ev_022_cap: 162.0, vn_ev_014_cap: 169.1, vn_ev_007_cap: 146.2, fleet_avg_temp: 25.9, vn_ev_022_temp: 24.7, vn_ev_014_temp: 26.4, vn_ev_007_temp: 28.0 },
  { cycle: 300, fleet_avg_soh: 95.3, vn_ev_022_soh: 97.4, vn_ev_014_soh: 94.9, vn_ev_007_soh: 91.8, fleet_avg_cap: 157.2, vn_ev_022_cap: 160.7, vn_ev_014_cap: 166.1, vn_ev_007_cap: 142.3, fleet_avg_temp: 26.6, vn_ev_022_temp: 25.1, vn_ev_014_temp: 27.3, vn_ev_007_temp: 29.4 },
  { cycle: 400, fleet_avg_soh: 93.8, vn_ev_022_soh: 96.7, vn_ev_014_soh: 93.3, vn_ev_007_soh: 89.2, fleet_avg_cap: 154.8, vn_ev_022_cap: 159.6, vn_ev_014_cap: 163.3, vn_ev_007_cap: 138.3, fleet_avg_temp: 27.4, vn_ev_022_temp: 25.6, vn_ev_014_temp: 28.2, vn_ev_007_temp: 30.8 },
  { cycle: 500, fleet_avg_soh: 92.1, vn_ev_022_soh: 95.9, vn_ev_014_soh: 91.7, vn_ev_007_soh: 86.7, fleet_avg_cap: 152.0, vn_ev_022_cap: 158.2, vn_ev_014_cap: 160.5, vn_ev_007_cap: 134.4, fleet_avg_temp: 28.0, vn_ev_022_temp: 26.0, vn_ev_014_temp: 29.0, vn_ev_007_temp: 31.7 },
  { cycle: 600, fleet_avg_soh: 90.6, vn_ev_022_soh: 95.2, vn_ev_014_soh: 90.1, vn_ev_007_soh: 84.4, fleet_avg_cap: 149.5, vn_ev_022_cap: 157.1, vn_ev_014_cap: 157.7, vn_ev_007_cap: 130.8, fleet_avg_temp: 28.8, vn_ev_022_temp: 26.4, vn_ev_014_temp: 29.8, vn_ev_007_temp: 32.9 },
  { cycle: 700, fleet_avg_soh: 89.0, vn_ev_022_soh: 94.5, vn_ev_014_soh: 88.6, vn_ev_007_soh: 82.1, fleet_avg_cap: 146.9, vn_ev_022_cap: 155.9, vn_ev_014_cap: 155.1, vn_ev_007_cap: 127.3, fleet_avg_temp: 29.7, vn_ev_022_temp: 26.8, vn_ev_014_temp: 30.6, vn_ev_007_temp: 34.0 },
  { cycle: 800, fleet_avg_soh: 87.5, vn_ev_022_soh: 93.8, vn_ev_014_soh: 87.2, vn_ev_007_soh: 79.9, fleet_avg_cap: 144.4, vn_ev_022_cap: 154.8, vn_ev_014_cap: 152.6, vn_ev_007_cap: 123.8, fleet_avg_temp: 30.6, vn_ev_022_temp: 27.1, vn_ev_014_temp: 31.3, vn_ev_007_temp: 35.1 },
  { cycle: 900, fleet_avg_soh: 86.0, vn_ev_022_soh: 93.1, vn_ev_014_soh: 85.9, vn_ev_007_soh: 77.6, fleet_avg_cap: 141.9, vn_ev_022_cap: 153.6, vn_ev_014_cap: 150.3, vn_ev_007_cap: 120.3, fleet_avg_temp: 31.2, vn_ev_022_temp: 27.5, vn_ev_014_temp: 32.1, vn_ev_007_temp: 36.2 },
  { cycle: 1000, fleet_avg_soh: 84.5, vn_ev_022_soh: 92.5, vn_ev_014_soh: 84.6, vn_ev_007_soh: 75.8, fleet_avg_cap: 139.4, vn_ev_022_cap: 152.6, vn_ev_014_cap: 148.1, vn_ev_007_cap: 117.5, fleet_avg_temp: 31.9, vn_ev_022_temp: 27.9, vn_ev_014_temp: 32.9, vn_ev_007_temp: 37.3 },
  { cycle: 1100, fleet_avg_soh: 83.2, vn_ev_022_soh: 91.9, vn_ev_014_soh: 83.3, vn_ev_007_soh: 74.6, fleet_avg_cap: 137.3, vn_ev_022_cap: 151.6, vn_ev_014_cap: 145.8, vn_ev_007_cap: 115.6, fleet_avg_temp: 32.6, vn_ev_022_temp: 28.2, vn_ev_014_temp: 33.6, vn_ev_007_temp: 38.1 },
  { cycle: 1200, fleet_avg_soh: 81.9, vn_ev_022_soh: 91.2, vn_ev_014_soh: 82.0, vn_ev_007_soh: 73.2, fleet_avg_cap: 135.1, vn_ev_022_cap: 150.5, vn_ev_014_cap: 143.5, vn_ev_007_cap: 113.5, fleet_avg_temp: 33.3, vn_ev_022_temp: 28.5, vn_ev_014_temp: 34.4, vn_ev_007_temp: 39.0 },
]

export const DEMO_RECENT_ACTIVITY = [
  {
    id: 'act-1',
    type: 'csv_ok',
    title: 'Cycle CSV accepted (strict)',
    detail: '120 rows validated and saved (cycle_summary v1.0).',
    battery_code: 'VN-EV-014',
    time: '12m ago',
    tone: 'ok',
    badge: 'Accepted',
  },
  {
    id: 'act-2',
    type: 'csv_fail',
    title: 'CSV upload rejected (strict)',
    detail: '2 rows failed bounds check (negative discharge_capacity_ah). Rolled back.',
    battery_code: 'VN-MOD-031',
    time: '48m ago',
    tone: 'error',
    badge: 'Rejected',
  },
  {
    id: 'act-3',
    type: 'eol_flag',
    title: 'Below 80% EOL assumption',
    detail: 'Observed SoH reached 77.4%; queued for second-life screening.',
    battery_code: 'VN-MOD-035',
    time: '2h ago',
    tone: 'warn',
    badge: 'Review',
  },
  {
    id: 'act-4',
    type: 'status',
    title: 'Moved to Second-Life',
    detail: 'Lifecycle status updated from active to second_life.',
    battery_code: 'VN-EV-007',
    time: '6h ago',
    tone: 'info',
    badge: 'Second-Life',
  },
  {
    id: 'act-5',
    type: 'register',
    title: 'Battery asset registered',
    detail: 'LFP pack (165 Ah nominal) added with 80% default EOL assumption.',
    battery_code: 'VN-EV-004',
    time: '1d ago',
    tone: 'neutral',
    badge: 'Registered',
  },
  {
    id: 'act-6',
    type: 'status',
    title: 'Pack marked Retired',
    detail: 'Observed SoH at 69.2% after 1,410 sample cycles.',
    battery_code: 'VN-EV-048',
    time: '2d ago',
    tone: 'error',
    badge: 'Retired',
  },
]

export function computeDemoSummary(assets = DEMO_FLEET_ASSETS) {
  const total = assets.length
  const statusCounts = { active: 0, second_life: 0, retired: 0, archived: 0 }
  const chemistryCounts = {}
  const levelCounts = { pack: 0, module: 0, cell: 0 }
  let sohSum = 0
  let belowEol = 0

  for (const asset of assets) {
    statusCounts[asset.lifecycle_status] = (statusCounts[asset.lifecycle_status] ?? 0) + 1
    chemistryCounts[asset.chemistry] = (chemistryCounts[asset.chemistry] ?? 0) + 1
    levelCounts[asset.asset_level] = (levelCounts[asset.asset_level] ?? 0) + 1
    sohSum += asset.soh_observed_pct
    if (asset.soh_observed_pct < asset.eol_soh_threshold_pct) {
      belowEol += 1
    }
  }

  const byStatus = [
    { name: 'Active', value: statusCounts.active, color: '#10b981' },
    { name: 'Second-Life', value: statusCounts.second_life, color: '#38bdf8' },
    { name: 'Retired', value: statusCounts.retired, color: '#f43f5e' },
    { name: 'Archived', value: statusCounts.archived, color: '#64748b' },
  ].filter((item) => item.value > 0)

  const chemistryColors = {
    NMC: '#10b981',
    LFP: '#38bdf8',
    NCA: '#a78bfa',
  }
  const byChemistry = Object.entries(chemistryCounts).map(([name, value]) => ({
    name,
    value,
    color: chemistryColors[name] ?? '#64748b',
  }))

  return {
    total,
    avgSoh: total > 0 ? sohSum / total : 0,
    belowEol,
    statusCounts,
    levelCounts,
    byStatus,
    byChemistry,
  }
}
