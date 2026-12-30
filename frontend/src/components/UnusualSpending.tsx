import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { getUnusual, type UnusualCategory, type UnusualData } from '../api'
import { formatMoney, formatMonth } from '../format'
import { getLastDay, getLastMonths } from '../months'

const monthOptions = getLastMonths(12)
const cardStyle = 'rounded-xl bg-white p-5 shadow-sm'

function getExtra(item: UnusualCategory) {
  return Number(item.spent) - Number(item.usual)
}

function getBadge(item: UnusualCategory) {
  const usual = Number(item.usual)
  return usual === 0 ? 'New' : `${Number((Number(item.spent) / usual).toFixed(1))}x`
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

  const categories = data?.categories ?? []
  const totalExtra = categories.reduce((total, item) => total + getExtra(item), 0)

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

      {data?.enough_months && categories.length === 0 && (
        <div className={`mt-4 flex items-center gap-4 ${cardStyle}`}>
          <span aria-hidden="true" className="flex size-11 items-center justify-center rounded-full bg-green-100 text-xl font-bold text-green-800">
            ✓
          </span>
          <div>
            <p className="font-semibold text-slate-900">Nothing unusual in {formatMonth(month)}</p>
            <p className="text-slate-600">Every category was close to your normal spending, or below it.</p>
          </div>
        </div>
      )}

      {categories.length > 0 && (
        <p className="mt-4 rounded-xl bg-amber-100 px-5 py-3 font-medium text-amber-900">
          {formatMoney(totalExtra, 0)} more than usual in {categories.length}{' '}
          {categories.length === 1 ? 'category' : 'categories'}
        </p>
      )}

      <ul className="mt-4 grid gap-4 md:grid-cols-2">
        {categories.map((item) => {
          const usualPercent = (Number(item.usual) / Number(item.spent)) * 100

          return (
            <li key={item.category} className={`${cardStyle} transition-shadow hover:shadow-md`}>
              <div className="flex items-start justify-between gap-4">
                <div>
                  <h3 className="font-medium text-slate-600">{item.category}</h3>
                  <p className="text-2xl font-bold text-slate-900">{formatMoney(item.spent, 0)}</p>
                </div>
                <span className="rounded-full bg-amber-100 px-3 py-1 text-lg font-bold text-amber-900">
                  {getBadge(item)}
                </span>
              </div>

              <div className="mt-4 flex h-3 gap-0.5 overflow-hidden rounded-full">
                <div className="bg-slate-400" style={{ width: `${usualPercent}%` }} />
                <div className="flex-1 bg-amber-600" />
              </div>
              <div className="mt-2 flex justify-between text-sm">
                <span className="text-slate-600">
                  <span className="mr-1.5 inline-block size-3 rounded-sm bg-slate-400" />
                  Usual {formatMoney(item.usual, 0)}
                </span>
                <span className="font-semibold text-amber-900">
                  <span className="mr-1.5 inline-block size-3 rounded-sm bg-amber-600" />
                  Extra {formatMoney(getExtra(item), 0)}
                </span>
              </div>

              <div className="mt-4 flex justify-between gap-4 rounded-lg bg-slate-100 p-3 text-sm">
                <span className="min-w-0">
                  <span className="block text-slate-600">Biggest payment</span>
                  <span className="block truncate font-medium text-slate-900">{item.biggest_merchant}</span>
                </span>
                <span className="self-end font-semibold text-slate-900">{formatMoney(item.biggest_amount, 0)}</span>
              </div>

              <Link
                to={`/transactions?category=${item.category}&type=transaction&from=${month}-01&to=${getLastDay(month)}`}
                className="mt-4 inline-block text-sm text-blue-700 underline"
              >
                See these transactions
              </Link>
            </li>
          )
        })}
      </ul>
    </section>
  )
}

export default UnusualSpending