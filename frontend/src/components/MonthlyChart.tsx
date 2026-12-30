import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { DashboardData } from '../api'
import { formatMoney, formatMonth } from '../format'

type Props = {
  months: DashboardData['months']
}

function MonthlyChart({ months }: Props) {
  // The backend sends amounts as text, but the chart needs numbers
  const data = months.map((item) => ({
    month: formatMonth(item.month, 'short'),
    Spent: Number(item.amount),
  }))

  return (
    <ResponsiveContainer width="100%" height={260}>
      <BarChart data={data} margin={{ top: 8, right: 8 }}>
        <CartesianGrid vertical={false} stroke="#e2e8f0" />
        <XAxis dataKey="month" tickLine={false} axisLine={false} stroke="#475569" />
        <YAxis
          width={75}
          tickLine={false}
          axisLine={false}
          stroke="#475569"
          tickFormatter={(value) => formatMoney(value, 0)}
        />
        <Tooltip
          cursor={{ fill: '#f1f5f9' }}
          itemStyle={{ color: '#0f172a' }}
          formatter={(value) => formatMoney(Number(value))}
        />
        <Bar dataKey="Spent" fill="#1d4ed8" maxBarSize={40} radius={[4, 4, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  )
}

export default MonthlyChart