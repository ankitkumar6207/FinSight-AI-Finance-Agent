import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { getUnusual, type UnusualCategory, type UnusualData } from '../api'
import { formatMoney, formatMonth } from '../format'
import { getLastDay, getLastMonths } from '../months'

const monthOptions = getLastMonths(12)
const cardStyle = 'rounded-xl bg-white p-5 shadow-sm'

function describe(item: UnusualCategory) {
  const usual = Number(item.usual)
  if (usual === 0) return "You don't usually spend on this"

  const times = Number((Number(item.spent) / usual).toFixed(1))
  return `${times} times your usual amount`
}

type Props = {
  onError: (error: Error) => void
}

function UnusualSpending({ onError }: Props) {
  const [month, setMonth] = useState(monthOptions[0])
  const [data, setData] = useState<UnusualData | null>(null)

  useEffect(() => {
    // If the user changes the month quickly, ignore the older answer
    let ignore = false

    getUnusual(month)
      .then((result) => {
        if (!ignore) setData(result)
      })
      .catch((err) => {
        if (!ignore) onError(err)
      })

    return () => {
      ignore = true
    }
  }, [month, onError])

  return (
    <section className="mt-12">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold text-slate-900">Unusual spending</h2>
          <p className="mt-1 text-slate-600">Categories where you spent much more than in your earlier months.</p>
        </div>
        <div>
          <label htmlFor="unusual-month" className="block font-medium">Month</label>
          <select
            id="unusual-month"
            value={month}
            onChange={(e) => setMonth(e.target.value)}
            className="mt-1 rounded-lg border border-slate-400 bg-white px-3 py-2"
          >
            {monthOptions.map((option) => (
              <option key={option} value={option}>{formatMonth(option)}</option>
            ))}
          </select>
        </div>
      </div>

      {data && !data.enough_months && (
        <p className={`mt-4 ${cardStyle}`}>
          We need at least 3 earlier months to know what is usual for you. Choose a later month, or read more
          months in <Link to="/settings" className="text-blue-700 underline">Settings</Link>.
        </p>
      )}

      {data?.enough_months && data.categories.length === 0 && (
        <p className={`mt-4 ${cardStyle}`}>Nothing unusual in {formatMonth(month)}.</p>
      )}

      <ul className="mt-4 grid gap-4 md:grid-cols-2">
        {data?.categories.map((item) => (
          <li key={item.category} className={cardStyle}>
            <h3 className="text-lg font-semibold text-slate-900">{item.category}</h3>
            <p className="font-medium text-amber-800">{describe(item)}</p>

            <div className="mt-4 flex justify-between text-sm">
              <span>{formatMonth(month)}</span>
              <span className="font-semibold">{formatMoney(item.spent)}</span>
            </div>
            <div className="mt-1 h-3 rounded-full bg-amber-600" />

            <div className="mt-3 flex justify-between text-sm">
              <span>Usual</span>
              <span className="font-semibold">{formatMoney(item.usual)}</span>
            </div>
            <div className="mt-1 h-3 rounded-full bg-slate-100">
              <div
                className="h-3 rounded-full bg-slate-500"
                style={{ width: `${(Number(item.usual) / Number(item.spent)) * 100}%` }}
              />
            </div>

            <p className="mt-4 text-sm text-slate-600">
              Biggest payment: {item.biggest_merchant}, {formatMoney(item.biggest_amount)}
            </p>
            <Link
              to={`/transactions?category=${item.category}&type=transaction&from=${month}-01&to=${getLastDay(month)}`}
              className="mt-2 inline-block text-sm text-blue-700 underline"
            >
              See these transactions
            </Link>
          </li>
        ))}
      </ul>
    </section>
  )
}

export default UnusualSpending