import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis } from 'recharts'
import type { ForecastData } from '../api'
import { formatMoney, formatMonth } from '../format'

type Props = {
  data: ForecastData
  expected: number
}

function ForecastChart({ data, expected }: Props) {
  const spent = Number(data.spent)

  // Each bar has up to three parts. The parts that a month does not need are 0
  const bars = [
    ...data.history.map((item) => ({
      month: formatMonth(item.month, 'short'),
      Spent: Number(item.amount),
      'Spent so far': 0,
      'Still expected': 0,
    })),
    {
      month: formatMonth(data.month, 'short'),
      Spent: 0,
      'Spent so far': spent,
      'Still expected': Math.max(expected - spent, 0),
    },
  ]

  return (
    <ResponsiveContainer width="100%" height={220}>
      <BarChart data={bars} margin={{ top: 8, right: 0, left: 0 }}>
        <XAxis dataKey="month" tickLine={false} axisLine={false} stroke="#475569" />
        <Tooltip
          cursor={{ fill: '#f1f5f9' }}
          itemStyle={{ color: '#0f172a' }}
          formatter={(value) => (Number(value) > 0 ? formatMoney(Number(value), 0) : null)}
          filterNull
        />
        <Bar dataKey="Spent" stackId="month" fill="#94a3b8" maxBarSize={44} radius={[6, 6, 0, 0]} />
        <Bar dataKey="Spent so far" stackId="month" fill="#1d4ed8" maxBarSize={44} />
        <Bar dataKey="Still expected" stackId="month" fill="#bfdbfe" maxBarSize={44} radius={[6, 6, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  )
}

export default ForecastChart