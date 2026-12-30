import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router'
import {
  disconnectGmail,
  getConnectUrl,
  getGmailStatus,
  syncGmail,
  updateMonths,
  type GmailStatus,
  type SyncResult,
} from '../api'
import Sidebar from '../components/Sidebar'

const monthOptions = [
  { value: 1, label: '1 month' },
  { value: 3, label: '3 months' },
  { value: 6, label: '6 months' },
  { value: 12, label: '1 year' },
]

function describeResult(result: SyncResult) {
  if (result.read === 0) return 'No new emails.'

  let text = `${result.read} emails read. ${result.saved} payments saved`
  if (result.joined > 0) text += `, ${result.joined} joined as duplicates`
  if (result.needs_review > 0) text += `, ${result.needs_review} need your review`
  if (result.remaining > 0) text += `. ${result.remaining} are left, so click Sync now again`
  return `${text}.`
}

function Settings() {
  const [gmail, setGmail] = useState<GmailStatus | null>(null)
  const [months, setMonths] = useState(1)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [syncing, setSyncing] = useState(false)
  const navigate = useNavigate()

  const showError = useCallback((err: Error) => {
    if (localStorage.getItem('token')) {
      setError(err.message)
    } else {
      navigate('/login')
    }
  }, [navigate])

  useEffect(() => {
    getGmailStatus()
      .then((status) => {
        setGmail(status)
        setMonths(status.months ?? 1)
      })
      .catch(showError)
  }, [showError])

  async function handleConnect() {
    setError('')
    try {
      const { url } = await getConnectUrl(months)
      window.location.assign(url)
    } catch (err) {
      showError(err as Error)
    }
  }

  async function handleMonthsChange(value: number) {
    setMonths(value)
    setMessage('')
    setError('')

    // Before connecting, there is nothing to save yet
    if (!gmail?.connected) return

    try {
      setGmail(await updateMonths(value))
      setMessage('Saved.')
    } catch (err) {
      showError(err as Error)
    }
  }

  async function handleSync() {
    setMessage('')
    setError('')
    setSyncing(true)

    try {
      setMessage(describeResult(await syncGmail()))
    } catch (err) {
      showError(err as Error)
    }

    // Also after an error, because Google may have ended our access
    getGmailStatus().then(setGmail).catch(showError)
    setSyncing(false)
  }

  async function handleDisconnect() {
    if (!window.confirm('Disconnect Gmail? Your saved transactions will stay.')) return
    setMessage('')
    setError('')

    try {
      await disconnectGmail()
      setGmail(await getGmailStatus())
      setMonths(1)
    } catch (err) {
      showError(err as Error)
    }
  }

  return (
    <div className="min-h-screen bg-slate-100 md:flex">
      <Sidebar />

      <main className="min-w-0 flex-1 p-6 md:p-10">
        <h1 className="text-3xl font-bold text-slate-900">Settings</h1>

        <section className="mt-6 max-w-2xl rounded-xl bg-white p-6 shadow-sm">
          <h2 className="text-xl font-semibold text-slate-900">Gmail</h2>
          <p className="mt-2 text-slate-600">
            FinSight reads only emails that look financial. It can't send or delete anything.
          </p>

          {!gmail && !error && <p className="mt-6">Loading...</p>}

          {gmail && (
            <>
              {gmail.connected && (
                <div className="mt-6">
                  <p className="font-semibold text-green-800">Connected: {gmail.gmail_address}</p>
                  {gmail.needs_reconnect ? (
                    <p className="mt-1 text-red-700">
                      Google ended our access, so new emails are not being read. Please connect Gmail again.
                    </p>
                  ) : (
                    <p className="mt-1 text-slate-600">New emails are read automatically.</p>
                  )}
                  <p className="mt-1 text-slate-600">
                    Last synced:{' '}
                    {gmail.last_synced_at ? new Date(gmail.last_synced_at).toLocaleString('en-IN') : 'Not yet'}
                  </p>
                </div>
              )}

              <label htmlFor="months" className="mt-6 block font-medium">
                How far back should we read?
              </label>
              <select
                id="months"
                value={months}
                onChange={(e) => handleMonthsChange(Number(e.target.value))}
                className="mt-1 rounded-lg border border-slate-400 px-3 py-2"
              >
                {monthOptions.map((option) => (
                  <option key={option.value} value={option.value}>{option.label}</option>
                ))}
              </select>

              <div className="mt-6">
                {gmail.connected ? (
                  <div className="flex flex-wrap gap-3">
                    {gmail.needs_reconnect ? (
                      <button
                        onClick={handleConnect}
                        className="rounded-lg bg-blue-700 px-5 py-2 font-semibold text-white hover:bg-blue-800"
                      >
                        Connect again
                      </button>
                    ) : (
                      <button
                        onClick={handleSync}
                        disabled={syncing}
                        className="rounded-lg bg-blue-700 px-5 py-2 font-semibold text-white hover:bg-blue-800 disabled:bg-slate-500"
                      >
                        {syncing ? 'Reading your emails...' : 'Sync now'}
                      </button>
                    )}
                    <button
                      onClick={handleDisconnect}
                      disabled={syncing}
                      className="rounded-lg border border-red-700 px-5 py-2 font-semibold text-red-700 hover:bg-red-50 disabled:opacity-50"
                    >
                      Disconnect
                    </button>
                  </div>
                ) : (
                  <>
                    <button
                      onClick={handleConnect}
                      className="rounded-lg bg-blue-700 px-5 py-2 font-semibold text-white hover:bg-blue-800"
                    >
                      Connect Gmail
                    </button>
                    <p className="mt-3 text-sm text-slate-600">
                      FinSight is in testing. Ask us to add your Gmail before connecting.
                    </p>
                  </>
                )}
              </div>
            </>
          )}

          {message && (
            <p role="status" className="mt-4 text-slate-800">
              {message} <Link to="/transactions" className="text-blue-700 underline">View transactions</Link>
            </p>
          )}
          {error && <p role="alert" className="mt-4 text-red-700">{error}</p>}
        </section>
      </main>
    </div>
  )
}

export default Settings