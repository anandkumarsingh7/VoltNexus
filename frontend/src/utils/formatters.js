// Indian locale (en-IN), INR (₹), DD/MM/YYYY, and metric unit formatters.
// Provided for consistent B2B formatting across VoltNexus without fabricating
// financial figures or unsupported valuations.

const inNumberCache = new Map()

function getNumberFormatter(fractionDigits) {
  if (!inNumberCache.has(fractionDigits)) {
    inNumberCache.set(
      fractionDigits,
      new Intl.NumberFormat('en-IN', {
        minimumFractionDigits: fractionDigits,
        maximumFractionDigits: fractionDigits,
      }),
    )
  }
  return inNumberCache.get(fractionDigits)
}

const inrFormatter = new Intl.NumberFormat('en-IN', {
  style: 'currency',
  currency: 'INR',
  minimumFractionDigits: 0,
  maximumFractionDigits: 2,
})

const dateINFormatter = new Intl.DateTimeFormat('en-IN', {
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
})

const timeINFormatter = new Intl.DateTimeFormat('en-IN', {
  hour: '2-digit',
  minute: '2-digit',
  second: '2-digit',
  hour12: true,
})

export function formatNumber(value, fractionDigits = 0) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '—'
  return getNumberFormatter(fractionDigits).format(Number(value))
}

export function formatInr(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '—'
  return inrFormatter.format(Number(value))
}

export function formatDateIN(value) {
  if (!value) return '—'
  const date = value instanceof Date ? value : new Date(value)
  if (Number.isNaN(date.getTime())) return '—'
  return dateINFormatter.format(date)
}

export function formatTimeIN(value) {
  if (!value) return 'Not checked yet'
  const date = value instanceof Date ? value : new Date(value)
  if (Number.isNaN(date.getTime())) return 'Not checked yet'
  return timeINFormatter.format(date)
}

export function formatPercent(value, fractionDigits = 1) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '—'
  return `${formatNumber(value, fractionDigits)}%`
}

export function formatAh(value, fractionDigits = 1) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '—'
  return `${formatNumber(value, fractionDigits)} Ah`
}

export function formatVoltage(value, fractionDigits = 1) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '—'
  return `${formatNumber(value, fractionDigits)} V`
}

export function formatEnergyKwh(value, fractionDigits = 1) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '—'
  return `${formatNumber(value, fractionDigits)} kWh`
}

export function formatTempC(value, fractionDigits = 1) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '—'
  return `${formatNumber(value, fractionDigits)} °C`
}

export function formatOhm(value, fractionDigits = 4) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '—'
  return `${formatNumber(value, fractionDigits)} Ω`
}
