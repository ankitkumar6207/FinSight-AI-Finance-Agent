import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router'
import { getDashboard, getProfile, type DashboardData } from '../api'
import MonthlyChart from '../components/MonthlyChart'
import Sidebar from '../components/Sidebar'
import { formatDate, formatMoney, formatMonth } from '../format'

function getLastMonths(count: number) {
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
function getLastDay(month: string) {
  const [year, number] = month.split('-').map(Number)
  return `${month}-${new Date(year, number, 0).getDate()}`
}

const monthOptions = getLastMonths(12)
const cardStyle = 'rounded-xl bg-white p-5 shadow-sm'

function Dashboard() {
  const [name, setName] = useState('')
  const [month, setMonth] = useState(monthOptions[0])
  const [data, setData] = useState<DashboardData | null>(null)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  const showError = useCallback((err: Error) => {
    if (localStorage.getItem('token')) {
      setError(err.message)
    } else {
      navigate('/login')
    }
  }, [navigate])

  useEffect(() => {
    getProfile().then((user) => setName(user.full_name)).catch(showError)
  }, [showError])

  useEffect(() => {
    // If the user changes the month quickly, ignore the older answer
    let ignore = false

    getDashboard(month)
      .then((result) => {
        if (ignore) return
        setData(result)
        setError('')
      })
      .catch((err) => {
        if (!ignore) showError(err)
      })

    return () => {
      ignore = true
    }
  }, [month, showError])

  // The biggest category gets the full bar
  const biggest = Number(data?.categories[0]?.amount ?? 0)

  return (
    <div className="min-h-screen bg-slate-100 md:flex">
      <Sidebar />

      <main className="min-w-0 flex-1 p-6 md:p-10">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold text-slate-900">{name ? `Welcome, ${name}` : 'Welcome'}</h1>
            <p className="mt-1 text-slate-600">Here is where your money went.</p>
          </div>

          <div>
            <label htmlFor="month" className="block font-medium">Month</label>
            <select
              id="month"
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

        {error && <p role="alert" className="mt-6 text-red-700">{error}</p>}
        {!data && !error && <p className="mt-6">Loading...</p>}

        {data && (
          <>
            <div className="mt-8 grid gap-4 sm:grid-cols-3">
              <div className={cardStyle}>
                <p className="text-slate-600">Spent</p>
                <p className="mt-1 text-2xl font-bold text-slate-900">{formatMoney(data.spent)}</p>
                <p className="mt-1 text-sm text-slate-600">Card bills are not included</p>
              </div>
              <div className={cardStyle}>
                <p className="text-slate-600">Refunds</p>
                <p className="mt-1 text-2xl font-bold text-green-800">{formatMoney(data.refunds)}</p>
                <p className="mt-1 text-sm text-slate-600">Money you got back</p>
              </div>
              <div className={cardStyle}>
                <p className="text-slate-600">Needs review</p>
                <p className="mt-1 text-2xl font-bold text-slate-900">{data.needs_review}</p>
                {data.needs_review > 0 ? (
                    <Link
                    to={`/transactions?status=review&from=${month}-01&to=${getLastDay(month)}`}
                    className="mt-1 block text-sm text-blue-700 underline"
                  >
                    Check them to add them to your total
                  </Link>
                ) : (
                  <p className="mt-1 text-sm text-slate-600">Nothing to check</p>
                )}
              </div>
            </div>

            <div className="mt-4 grid gap-4 lg:grid-cols-2">
              <section className={cardStyle}>
                <h2 className="text-xl font-semibold text-slate-900">Where it went</h2>
                {data.categories.length === 0 && (
                  <p className="mt-4 text-slate-600">
                    No payments in {formatMonth(month)}. Choose another month, or{' '}
                    <Link to="/settings" className="text-blue-700 underline">sync your Gmail</Link>.
                  </p>
                )}
                <ul className="mt-4 space-y-4">
                  {data.categories.map((item) => (
                    <li key={item.category}>
                      <div className="flex justify-between">
                        <span>{item.category}</span>
                        <span className="font-semibold">{formatMoney(item.amount)}</span>
                      </div>
                      <div className="mt-1 h-3 rounded bg-slate-100">
                        <div
                          className="h-3 rounded bg-blue-700"
                          style={{ width: `${(Number(item.amount) / biggest) * 100}%` }}
                        />
                      </div>
                    </li>
                  ))}
                </ul>
              </section>

              <section className={cardStyle}>
                <h2 className="mb-4 text-xl font-semibold text-slate-900">Spending in the last 6 months</h2>
                <MonthlyChart months={data.months} />
              </section>
            </div>

            <section className={`mt-4 ${cardStyle}`}>
              <div className="flex justify-between">
                <h2 className="text-xl font-semibold text-slate-900">Recent payments</h2>
                <Link to="/transactions" className="text-blue-700 underline">See all</Link>
              </div>
              {data.recent.length === 0 && <p className="mt-4 text-slate-600">No payments this month.</p>}
              <ul className="mt-2">
                {data.recent.map((item) => (
                  <li key={item.id} className="flex justify-between gap-4 border-t border-slate-200 py-3 first:border-t-0">
                    <div className="min-w-0">
                      <p className="truncate font-medium">{item.merchant ?? 'Unknown shop'}</p>
                      <p className="text-sm text-slate-600">{formatDate(item.transaction_date)} · {item.category}</p>
                    </div>
                    <p className="whitespace-nowrap font-semibold">{formatMoney(item.amount ?? 0)}</p>
                  </li>
                ))}
              </ul>
            </section>
          </>
        )}
      </main>
    </div>
  )
}

export default Dashboard