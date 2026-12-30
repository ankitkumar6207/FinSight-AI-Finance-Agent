import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router'
import { getSubscriptions, type SubscriptionsData } from '../api'
import Forecast from '../components/Forecast'
import Sidebar from '../components/Sidebar'
import SubscriptionCard from '../components/SubscriptionCard'
import UnusualSpending from '../components/UnusualSpending'
import { describeDays, formatMoney } from '../format'

const cardStyle = 'rounded-xl bg-white p-5 shadow-sm'

function Insights() {
  const [data, setData] = useState<SubscriptionsData | null>(null)
  const [filter, setFilter] = useState('all')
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
    getSubscriptions().then(setData).catch(showError)
  }, [showError])

  const all = data?.subscriptions ?? []
  const active = all.filter((item) => item.active)
  const stopped = all.filter((item) => !item.active)

  const filters = [
    { value: 'all', label: 'All', items: all },
    { value: 'active', label: 'Active', items: active },
    { value: 'stopped', label: 'May have stopped', items: stopped },
  ]
  const shown = filters.find((option) => option.value === filter)?.items ?? all

  // The payment that comes first
  const next = [...active].sort((a, b) => a.days_left - b.days_left)[0]

  return (
    <div className="min-h-screen bg-slate-100 md:flex">
      <Sidebar />

      <main className="min-w-0 flex-1 p-6 md:p-10">
        <div className="max-w-4xl">
          <h1 className="text-3xl font-bold text-slate-900">Insights</h1>

          <h2 className="mt-6 text-xl font-semibold text-slate-900">Subscriptions</h2>
          <p className="mt-1 text-slate-600">
            Shops that charged you a similar amount about once a month, at least 3 times.
          </p>

          {error && <p role="alert" className="mt-4 text-red-700">{error}</p>}
          {!data && !error && <p className="mt-4">Loading...</p>}

          {data && all.length === 0 && (
            <div className={`mt-4 ${cardStyle}`}>
              <p className="font-semibold text-slate-900">No subscriptions found</p>
              <p className="mt-1 text-slate-600">
                Reading more months in{' '}
                <Link to="/settings" className="text-blue-700 underline">Settings</Link> can help to find them.
              </p>
            </div>
          )}

          {data && all.length > 0 && (
            <>
              <div className="mt-4 grid gap-4 sm:grid-cols-3">
                <div className={cardStyle}>
                  <p className="text-slate-600">Every month</p>
                  <p className="mt-1 text-2xl font-bold text-slate-900">{formatMoney(data.monthly_total)}</p>
                </div>
                <div className={cardStyle}>
                  <p className="text-slate-600">Every year</p>
                  <p className="mt-1 text-2xl font-bold text-slate-900">
                    {formatMoney(Number(data.monthly_total) * 12)}
                  </p>
                </div>
                <div className={cardStyle}>
                  <p className="text-slate-600">Next payment</p>
                  <p className="mt-1 text-2xl font-bold text-slate-900">
                    {next ? describeDays(next.days_left) : 'None'}
                  </p>
                  {next && (
                    <p className="mt-1 truncate text-sm text-slate-600">
                      {next.merchant}, {formatMoney(next.amount)}
                    </p>
                  )}
                </div>
              </div>

              <div className="mt-6 flex flex-wrap gap-2">
                {filters.map((option) => (
                  <button
                    key={option.value}
                    onClick={() => setFilter(option.value)}
                    aria-pressed={filter === option.value}
                    className={`rounded-full border px-4 py-1.5 font-medium ${
                      filter === option.value
                        ? 'border-blue-700 bg-blue-700 text-white'
                        : 'border-slate-400 bg-white text-slate-800 hover:bg-slate-50'
                    }`}
                  >
                    {option.label} ({option.items.length})
                  </button>
                ))}
              </div>

              {shown.length === 0 && <p className="mt-6 text-slate-600">Nothing here.</p>}
              <ul className="mt-4 space-y-3">
                {shown.map((item) => <SubscriptionCard key={item.merchant} item={item} />)}
              </ul>
            </>
          )}

          <UnusualSpending onError={showError} />
          <Forecast onError={showError} />
        </div>
      </main>
    </div>
  )
}

export default Insights