// The current month and the months before it, like ["2026-12", "2026-11"]
export function getLastMonths(count: number) {
  const today = new Date()
  const months = []

  for (let i = 0; i < count; i++) {
    const date = new Date(today.getFullYear(), today.getMonth() - i, 1)
    const number = String(date.getMonth() + 1).padStart(2, '0')
    months.push(`${date.getFullYear()}-${number}`)
  }
  return months
}

// "2026-10" becomes "2026-10-31"
export function getLastDay(month: string) {
  const [year, number] = month.split('-').map(Number)
  return `${month}-${new Date(year, number, 0).getDate()}`
}