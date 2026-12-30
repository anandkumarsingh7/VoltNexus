import { BrandMarkIcon, CheckCircleIcon, ShieldIcon } from './Icons.jsx'
import StatusPill from './StatusPill.jsx'

// Lightweight, zero-dependency inline SVG + CSS product schematic for the landing hero.
// Intentionally avoids importing Recharts on `/` so the public page stays fast.
export default function LandingPreview() {
  return (
    <div
      className="relative overflow-hidden rounded-3xl border border-slate-800/90 bg-slate-900/80 p-5 shadow-[0_24px_80px_-24px_rgba(0,0,0,0.75)] sm:p-6"
      aria-label="Illustrative VoltNexus interface schematic"
    >
      <div
        className="pointer-events-none absolute -right-20 -top-20 h-56 w-56 rounded-full bg-emerald-500/10 blur-3xl"
        aria-hidden="true"
      />

      {/* Top schematic bar */}
      <div className="relative flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/80 pb-4">
        <div className="flex items-center gap-2.5">
          <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-emerald-500/12 text-emerald-400 ring-1 ring-emerald-500/25">
            <BrandMarkIcon className="h-4 w-4" />
          </span>
          <div>
            <p className="text-xs font-semibold text-slate-100">Cycle-Summary Workspace</p>
            <p className="font-mono text-[10px] text-slate-400">schema: cycle_summary v1.0</p>
          </div>
        </div>
        <StatusPill label="Illustrative Preview" tone="demo" className="px-2 py-0.5 text-[10px]" />
      </div>

      {/* Inline SVG degradation curve schematic */}
      <div className="relative mt-5 rounded-2xl border border-slate-800/90 bg-slate-950/80 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
          <span className="font-medium text-slate-200">Observed SoH Curve Concept (%)</span>
          <span className="font-mono text-[10px] text-amber-300">80% EOL assumption</span>
        </div>

        <svg
          viewBox="0 0 420 150"
          className="mt-3 h-auto w-full"
          role="img"
          aria-label="Illustrative schematic showing LFP, average, and NMC capacity retention curves against an 80 percent EOL reference line"
        >
          <defs>
            <linearGradient id="vn-hero-fill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#10b981" stopOpacity="0.22" />
              <stop offset="100%" stopColor="#10b981" stopOpacity="0" />
            </linearGradient>
          </defs>

          {/* Horizontal grid */}
          {[22, 54, 86, 118].map((y) => (
            <line
              key={y}
              x1="28"
              y1={y}
              x2="404"
              y2={y}
              stroke="#1e293b"
              strokeDasharray="3 4"
              strokeWidth="1"
            />
          ))}

          {/* Y-axis labels */}
          <text x="22" y="26" fill="#64748b" fontSize="9" textAnchor="end" fontFamily="monospace">
            100
          </text>
          <text x="22" y="58" fill="#64748b" fontSize="9" textAnchor="end" fontFamily="monospace">
            90
          </text>
          <text x="22" y="90" fill="#fbbf24" fontSize="9" textAnchor="end" fontFamily="monospace">
            80
          </text>
          <text x="22" y="122" fill="#64748b" fontSize="9" textAnchor="end" fontFamily="monospace">
            70
          </text>

          {/* 80% EOL assumption line */}
          <line
            x1="28"
            y1="86"
            x2="404"
            y2="86"
            stroke="#f59e0b"
            strokeDasharray="5 4"
            strokeWidth="1.25"
          />

          {/* Area under average curve */}
          <path
            d="M28 24 C108 32, 198 46, 290 62 C338 70, 372 75, 404 79 L404 128 L28 128 Z"
            fill="url(#vn-hero-fill)"
          />

          {/* LFP schematic line */}
          <path
            d="M28 24 C122 29, 224 38, 404 51"
            fill="none"
            stroke="#38bdf8"
            strokeWidth="1.75"
            strokeOpacity="0.9"
          />

          {/* Fleet average schematic line (dashed emerald) */}
          <path
            d="M28 24 C108 32, 198 46, 290 62 C338 70, 372 75, 404 79"
            fill="none"
            stroke="#10b981"
            strokeWidth="2.25"
            strokeDasharray="6 4"
          />

          {/* Higher-aging NMC schematic line */}
          <path
            d="M28 24 C96 42, 186 64, 272 88 C328 101, 368 107, 404 111"
            fill="none"
            stroke="#94a3b8"
            strokeWidth="1.6"
            strokeOpacity="0.85"
          />

          {/* Markers on emerald average */}
          {[
            [28, 24],
            [122, 36],
            [216, 50],
            [310, 66],
            [404, 79],
          ].map(([cx, cy]) => (
            <circle
              key={`${cx}-${cy}`}
              cx={cx}
              cy={cy}
              r="3"
              fill="#10b981"
              stroke="#020617"
              strokeWidth="1.25"
            />
          ))}

          {/* X-axis labels */}
          <text x="28" y="143" fill="#64748b" fontSize="9" fontFamily="monospace">
            Cycle 0
          </text>
          <text x="206" y="143" fill="#64748b" fontSize="9" textAnchor="middle" fontFamily="monospace">
            600
          </text>
          <text x="404" y="143" fill="#64748b" fontSize="9" textAnchor="end" fontFamily="monospace">
            1,200
          </text>
        </svg>

        <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1.5 text-[10px] text-slate-400">
          <span className="inline-flex items-center gap-1.5">
            <span className="h-0 w-3 border-t-2 border-dashed border-emerald-400" aria-hidden="true" />
            <span>Fleet Avg (schematic)</span>
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full bg-sky-400" aria-hidden="true" />
            <span>LFP profile</span>
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full bg-slate-400" aria-hidden="true" />
            <span>Aging NMC profile</span>
          </span>
        </div>
      </div>

      {/* Bottom architectural capability strip */}
      <div className="relative mt-4 grid gap-2.5 sm:grid-cols-2">
        <div className="rounded-xl border border-slate-800/80 bg-slate-950/65 p-3">
          <div className="flex items-center gap-2 text-[11px] font-semibold text-slate-200">
            <CheckCircleIcon className="h-3.5 w-3.5 text-emerald-400" />
            <span>Strict CSV Gate</span>
          </div>
          <p className="mt-1 text-[11px] leading-relaxed text-slate-400">
            One battery per file, atomic rollback on errors, SHA-256 duplicate protection.
          </p>
        </div>

        <div className="rounded-xl border border-slate-800/80 bg-slate-950/65 p-3">
          <div className="flex items-center gap-2 text-[11px] font-semibold text-slate-200">
            <ShieldIcon className="h-3.5 w-3.5 text-emerald-400" />
            <span>Owner Isolation</span>
          </div>
          <p className="mt-1 text-[11px] leading-relaxed text-slate-400">
            Argon2id + HttpOnly rotating sessions; cross-user IDs return 404 Not Found.
          </p>
        </div>
      </div>
    </div>
  )
}
