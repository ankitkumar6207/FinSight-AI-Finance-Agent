import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { getForecast, type ForecastData } from '../api'
import { formatMoney, formatMonth } from '../format'
import ForecastChart from './ForecastChart'

const cardStyle = 'mt-4 rounded-xl bg-white p-6 shadow-sm'

type Props = {
  onError: (error: Error) => void
}

function Forecast({ onError }: Props) {
  const [data, setData] = useState<ForecastData | null>(null)

  useEffect(() => {
    getForecast().then(setData).catch(onError)
  }, [onError])

  if (!data) return null

  const forecast = data.forecast
  const spent = Number(data.spent)
  const expected = Number(forecast?.expected ?? 0)
  const difference = Math.abs(expected - spent)
  const tooMuch = spent > expected

  return (
    <section className="mt-12">
      <h2 className="text-xl font-semibold text-slate-900">Forecast for {formatMonth(data.month)}</h2>
      <p className="mt-1 text-slate-600">A rough estimate from your earlier months. One big payment can change it a lot.</p>

      {!forecast && (
        <p className={cardStyle}>
          We need at least 5 finished months to make an estimate. You can read more months in{' '}
          <Link to="/settings" className="text-blue-700 underline">Settings</Link>.
        </p>
      )}

      {forecast && (
        <div className={cardStyle}>
          <div className="grid gap-8 md:grid-cols-2">
            <div>
              <span
                className={`inline-block rounded-full px-3 py-1 text-sm font-semibold ${
                  tooMuch ? 'bg-amber-100 text-amber-900' : 'bg-green-100 text-green-900'
                }`}
              >
                {tooMuch ? 'More than expected' : 'Within your estimate'}
              </span>

              <p className="mt-4 text-slate-600">Expected this month</p>
              <p className="text-4xl font-bold text-slate-900">{formatMoney(expected, 0)}</p>
              <p className="mt-1 text-sm text-slate-600">
                Could be {formatMoney(forecast.low, 0)} to {formatMoney(forecast.high, 0)}
              </p>

              <dl className="mt-6 grid grid-cols-2 gap-3">
                <div className="rounded-lg bg-slate-100 p-3">
                  <dt className="text-sm text-slate-600">Spent so far</dt>
                  <dd className="text-lg font-semibold text-slate-900">{formatMoney(spent, 0)}</dd>
                </div>
                <div className="rounded-lg bg-slate-100 p-3">
                  <dt className="text-sm text-slate-600">{tooMuch ? 'Over by' : 'Left'}</dt>
                  <dd className={`text-lg font-semibold ${tooMuch ? 'text-amber-800' : 'text-slate-900'}`}>
                    {formatMoney(difference, 0)}
                  </dd>
                </div>
              </dl>
            </div>

            <div>
              <ForecastChart data={data} expected={expected} />
              <ul className="mt-2 flex flex-wrap justify-center gap-x-4 gap-y-1 text-sm text-slate-600">
                <li><span className="mr-1.5 inline-block size-3 rounded-sm bg-slate-400" />Earlier months</li>
                <li><span className="mr-1.5 inline-block size-3 rounded-sm bg-blue-700" />Spent so far</li>
                <li><span className="mr-1.5 inline-block size-3 rounded-sm bg-blue-200" />Still expected</li>
              </ul>
            </div>
          </div>

          <details className="mt-6 border-t border-slate-200 pt-4">
            <summary className="cursor-pointer font-medium text-blue-700">How was this estimated?</summary>
            <p className="mt-2 text-sm text-slate-600">
              We tested 3 methods on your past months and used the one with the smallest average error.
            </p>
            <ul className="mt-3 grid gap-3 sm:grid-cols-3">
              {forecast.methods.map((method) => {
                const best = method.name === forecast.best_method
                return (
                  <li
                    key={method.name}
                    className={`rounded-lg border p-3 text-sm ${best ? 'border-blue-700 bg-blue-50' : 'border-slate-200'}`}
                  >
                    <p className="font-medium text-slate-900">{method.name}</p>
                    <p className="mt-1 text-slate-600">Wrong by {formatMoney(method.error, 0)}</p>
                    {best && <p className="mt-1 font-semibold text-blue-800">Used for you</p>}
                  </li>
                )
              })}
            </ul>
          </details>
        </div>
      )}
    </section>
  )
}

export default Forecast