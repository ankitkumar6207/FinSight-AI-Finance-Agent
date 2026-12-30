import { useState } from 'react'
import { Link } from 'react-router'
import type { Subscription } from '../api'
import { describeDays, formatDate, formatMoney } from '../format'

type Props = {
  item: Subscription
}

function getProgress(item: Subscription) {
  const day = 24 * 60 * 60 * 1000
  const total = (Date.parse(item.next_date) - Date.parse(item.last_date)) / day
  const passed = total - item.days_left

  // Keep it between 0 and 100, even if the payment is late
  return Math.min(Math.max((passed / total) * 100, 0), 100)
}

function SubscriptionCard({ item }: Props) {
  const [open, setOpen] = useState(false)
  const highest = Math.max(...item.payments.map((payment) => Number(payment.amount)))

  return (
    <li className="rounded-xl bg-white shadow-sm transition-shadow hover:shadow-md">
      <button
        onClick={() => setOpen(!open)}
        aria-expanded={open}
        className="flex w-full items-center gap-4 rounded-xl p-5 text-left"
      >
        <span
          aria-hidden="true"
          className={`flex size-11 shrink-0 items-center justify-center rounded-full text-lg font-bold ${
            item.active ? 'bg-blue-100 text-blue-800' : 'bg-slate-200 text-slate-700'
          }`}
        >
          {item.merchant[0].toUpperCase()}
        </span>

        <span className="min-w-0 flex-1">
          <span className="flex justify-between gap-4 font-semibold text-slate-900">
            <span className="truncate">{item.merchant}</span>
            <span>{formatMoney(item.amount)}</span>
          </span>
          <span className="mt-1 flex justify-between gap-4 text-sm text-slate-600">
            <span>{item.active ? `Next around ${formatDate(item.next_date)}` : `Last paid ${formatDate(item.last_date)}`}</span>
            <span className="whitespace-nowrap">
              {item.active ? describeDays(item.days_left) : 'May have stopped'}
            </span>
          </span>
          {item.active && (
            <span className="mt-3 block h-1.5 rounded-full bg-slate-200">
              <span className="block h-1.5 rounded-full bg-blue-700" style={{ width: `${getProgress(item)}%` }} />
            </span>
          )}
        </span>

        <svg
          viewBox="0 0 20 20"
          aria-hidden="true"
          className={`size-5 shrink-0 fill-none stroke-slate-600 stroke-2 transition-transform ${open ? 'rotate-180' : ''}`}
        >
          <path d="M5 8l5 5 5-5" />
        </svg>
      </button>

      {open && (
        <div className="px-5 pb-5 sm:pl-20">
          <p className="text-sm font-medium text-slate-900">Past payments</p>
          <ul className="mt-2 space-y-2">
            {item.payments.map((payment) => (
              <li key={payment.date} className="flex items-center gap-3 text-sm">
                <span className="w-24 text-slate-600">{formatDate(payment.date)}</span>
                <span className="flex-1">
                  <span
                    className="block h-2 rounded-full bg-blue-700"
                    style={{ width: `${(Number(payment.amount) / highest) * 100}%` }}
                  />
                </span>
                <span className="w-20 text-right">{formatMoney(payment.amount)}</span>
              </li>
            ))}
          </ul>
          <Link
            to={`/transactions?shop=${encodeURIComponent(item.merchant)}`}
            className="mt-4 inline-block text-sm text-blue-700 underline"
          >
            See these transactions
          </Link>
        </div>
      )}
    </li>
  )
}

export default SubscriptionCard