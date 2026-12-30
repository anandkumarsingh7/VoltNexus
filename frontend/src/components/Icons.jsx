function SvgBase({ className = 'h-5 w-5', children }) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.75"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
      aria-hidden="true"
    >
      {children}
    </svg>
  )
}

export function BrandMarkIcon({ className = 'h-5 w-5' }) {
  return (
    <SvgBase className={className}>
      <path d="M13 2 4 14h6l-1 8 9-12h-6l1-8Z" />
    </SvgBase>
  )
}

export function DashboardIcon({ className }) {
  return (
    <SvgBase className={className}>
      <rect x="3" y="3" width="7" height="7" rx="1.5" />
      <rect x="14" y="3" width="7" height="7" rx="1.5" />
      <rect x="14" y="14" width="7" height="7" rx="1.5" />
      <rect x="3" y="14" width="7" height="7" rx="1.5" />
    </SvgBase>
  )
}

export function BatteryIcon({ className }) {
  return (
    <SvgBase className={className}>
      <rect x="2" y="7" width="18" height="10" rx="2" />
      <path d="M22 11v2" />
      <path d="M6 10v4" />
      <path d="M10 10v4" />
    </SvgBase>
  )
}

export function UploadIcon({ className }) {
  return (
    <SvgBase className={className}>
      <path d="M12 16V4" />
      <path d="m7 9 5-5 5 5" />
      <path d="M4 20h16" />
    </SvgBase>
  )
}

export function LayersIcon({ className }) {
  return (
    <SvgBase className={className}>
      <path d="m12 3 9 5-9 5-9-5 9-5Z" />
      <path d="m3 12 9 5 9-5" />
      <path d="m3 17 9 5 9-5" />
    </SvgBase>
  )
}

export function RecycleIcon({ className }) {
  return (
    <SvgBase className={className}>
      <path d="M7 19H4.8a1.8 1.8 0 0 1-1.5-2.8L6 12" />
      <path d="m11 19 3-3-3-3" />
      <path d="M14 16H7" />
      <path d="M17.5 19H19a2 2 0 0 0 1.7-3l-2.3-4" />
      <path d="m13 4-1.5-2.4a1.8 1.8 0 0 0-3 0L6.5 5" />
      <path d="M11 4h6.2a2 2 0 0 1 1.7 3l-1 1.8" />
    </SvgBase>
  )
}

export function CompassIcon({ className }) {
  return (
    <SvgBase className={className}>
      <circle cx="12" cy="12" r="9" />
      <path d="m16 8-2.5 5.5L8 16l2.5-5.5L16 8Z" />
    </SvgBase>
  )
}

export function FileTextIcon({ className }) {
  return (
    <SvgBase className={className}>
      <path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8l-5-5Z" />
      <path d="M14 3v5h5" />
      <path d="M9 13h6" />
      <path d="M9 17h4" />
    </SvgBase>
  )
}

export function MenuIcon({ className }) {
  return (
    <SvgBase className={className}>
      <path d="M4 7h16" />
      <path d="M4 12h16" />
      <path d="M4 17h16" />
    </SvgBase>
  )
}

export function CloseIcon({ className }) {
  return (
    <SvgBase className={className}>
      <path d="M18 6 6 18" />
      <path d="m6 6 12 12" />
    </SvgBase>
  )
}

export function RefreshIcon({ className }) {
  return (
    <SvgBase className={className}>
      <path d="M21 12a9 9 0 1 1-2.64-6.36L21 8" />
      <path d="M21 3v5h-5" />
    </SvgBase>
  )
}

export function ShieldIcon({ className }) {
  return (
    <SvgBase className={className}>
      <path d="M12 3 5 6v6c0 4.6 3 7.8 7 9 4-1.2 7-4.4 7-9V6l-7-3Z" />
    </SvgBase>
  )
}

export function ArrowRightIcon({ className }) {
  return (
    <SvgBase className={className}>
      <path d="M5 12h14" />
      <path d="m13 6 6 6-6 6" />
    </SvgBase>
  )
}

export function SearchIcon({ className }) {
  return (
    <SvgBase className={className}>
      <circle cx="11" cy="11" r="7" />
      <path d="m20 20-3.5-3.5" />
    </SvgBase>
  )
}

export function AlertTriangleIcon({ className }) {
  return (
    <SvgBase className={className}>
      <path d="M10.3 3.9 2.4 18a2 2 0 0 0 1.7 3h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z" />
      <path d="M12 9v4" />
      <path d="M12 17h.01" />
    </SvgBase>
  )
}

export function ActivityIcon({ className }) {
  return (
    <SvgBase className={className}>
      <path d="M22 12h-4l-3 7-6-14-3 7H2" />
    </SvgBase>
  )
}

export function CheckCircleIcon({ className }) {
  return (
    <SvgBase className={className}>
      <circle cx="12" cy="12" r="9" />
      <path d="m8.5 12.5 2.5 2.5 4.5-5" />
    </SvgBase>
  )
}

export function TrendingUpIcon({ className }) {
  return (
    <SvgBase className={className}>
      <path d="m3 17 6-6 4 4 8-8" />
      <path d="M14 7h7v7" />
    </SvgBase>
  )
}

export function SortIcon({ className }) {
  return (
    <SvgBase className={className}>
      <path d="m8 9 4-4 4 4" />
      <path d="m16 15-4 4-4-4" />
    </SvgBase>
  )
}

export function LockIcon({ className }) {
  return (
    <SvgBase className={className}>
      <rect x="4" y="11" width="16" height="10" rx="2" />
      <path d="M8 11V7a4 4 0 0 1 8 0v4" />
    </SvgBase>
  )
}

export function KeyIcon({ className }) {
  return (
    <SvgBase className={className}>
      <circle cx="8" cy="15" r="4" />
      <path d="m10.8 12.2 9.2-9.2" />
      <path d="m16 7 3 3" />
      <path d="m18.5 4.5 2 2" />
    </SvgBase>
  )
}

export function DatabaseIcon({ className }) {
  return (
    <SvgBase className={className}>
      <ellipse cx="12" cy="5" rx="8" ry="3" />
      <path d="M4 5v6c0 1.7 3.6 3 8 3s8-1.3 8-3V5" />
      <path d="M4 11v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6" />
    </SvgBase>
  )
}

export function ChevronDownIcon({ className }) {
  return (
    <SvgBase className={className}>
      <path d="m6 9 6 6 6-6" />
    </SvgBase>
  )
}

export function ArrowLeftIcon({ className }) {
  return (
    <SvgBase className={className}>
      <path d="M19 12H5" />
      <path d="m11 18-6-6 6-6" />
    </SvgBase>
  )
}

export function NavIcon({ name, className = 'h-4 w-4 shrink-0' }) {
  switch (name) {
    case 'dashboard':
      return <DashboardIcon className={className} />
    case 'battery':
      return <BatteryIcon className={className} />
    case 'upload':
      return <UploadIcon className={className} />
    case 'layers':
      return <LayersIcon className={className} />
    case 'recycle':
      return <RecycleIcon className={className} />
    case 'compass':
      return <CompassIcon className={className} />
    case 'file':
      return <FileTextIcon className={className} />
    default:
      return <DashboardIcon className={className} />
  }
}
