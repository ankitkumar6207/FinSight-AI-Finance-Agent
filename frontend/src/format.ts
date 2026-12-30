export function formatMoney(amount: string | number, decimals = 2) {
  return Number(amount).toLocaleString('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  })
}

// "2026-10" becomes "October 2026", or "Oct" when the style is short
export function formatMonth(month: string, style: 'long' | 'short' = 'long') {
  return new Date(`${month}-01`).toLocaleDateString('en-IN', {
    month: style,
    year: style === 'long' ? 'numeric' : undefined,
    timeZone: 'UTC',
  })
}

// "2026-10-08" becomes "8 Oct 2026"
export function formatDate(date: string | null) {
  if (!date) return '–'
  return new Date(date).toLocaleDateString('en-IN', { dateStyle: 'medium', timeZone: 'UTC' })
}

export function describeDays(days: number) {
  if (days === 0) return 'Today'
  if (days === 1) return 'Tomorrow'
  if (days < 0) return `Expected ${formatDays(-days)} ago`
  return `In ${formatDays(days)}`
}

function formatDays(days: number) {
  return days === 1 ? '1 day' : `${days} days`
}