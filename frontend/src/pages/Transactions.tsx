import { useCallback, useEffect, useState } from 'react'
import { useNavigate } from 'react-router'
import { addEmail, getTransactions, type Transaction } from '../api'
import Sidebar from '../components/Sidebar'
import TransactionRow from '../components/TransactionRow'

function Transactions() {
  const [transactions, setTransactions] = useState<Transaction[]>([])
  const [subject, setSubject] = useState('')
  const [text, setText] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [reading, setReading] = useState(false)
  const navigate = useNavigate()

  const showError = useCallback((err: Error) => {
    // If the login has expired, the token is already removed
    if (localStorage.getItem('token')) {
      setError(err.message)
    } else {
      navigate('/login')
    }
  }, [navigate])

  const loadTransactions = useCallback(() => {
    getTransactions().then(setTransactions).catch(showError)
  }, [showError])

  useEffect(() => {
    loadTransactions()
  }, [loadTransactions])

  async function handleSubmit(event: React.SubmitEvent) {
    event.preventDefault()
    setMessage('')
    setError('')
    setReading(true)

    try {
      const result = await addEmail(subject, text)

      if (result.saved) {
        setMessage(result.transaction.needs_review
          ? 'Saved, but please check the details below.'
          : 'Transaction saved.')
        setSubject('')
        setText('')
        loadTransactions()
      } else {
        setMessage(`Not saved. This email's type is "${result.type}", so no money moved.`)
      }
    } catch (err) {
      showError(err as Error)
    }

    setReading(false)
  }

  return (
    <div className="min-h-screen bg-slate-100 md:flex">
      <Sidebar />

      <main className="min-w-0 flex-1 p-6 md:p-10">
        <h1 className="text-3xl font-bold text-slate-900">Transactions</h1>

        <form onSubmit={handleSubmit} className="mt-6 rounded-xl bg-white p-6 shadow-sm">
          <label htmlFor="subject" className="block font-medium">Subject (optional)</label>
          <input
            id="subject"
            value={subject}
            onChange={(e) => setSubject(e.target.value)}
            maxLength={500}
            className="mt-1 w-full rounded-lg border border-slate-400 px-3 py-2"
          />

          <label htmlFor="text" className="mt-4 block font-medium">Paste an email</label>
          <textarea
            id="text"
            value={text}
            onChange={(e) => setText(e.target.value)}
            maxLength={10000}
            rows={4}
            required
            className="mt-1 w-full rounded-lg border border-slate-400 px-3 py-2"
          />

          <button
            disabled={reading}
            className="mt-4 rounded-lg bg-blue-700 px-5 py-2 font-semibold text-white hover:bg-blue-800 disabled:bg-slate-500"
          >
            {reading ? 'Reading...' : 'Read email'}
          </button>

          {message && <p role="status" className="mt-4 text-slate-800">{message}</p>}
          {error && <p role="alert" className="mt-4 text-red-700">{error}</p>}
        </form>

        <div className="relative mt-6 overflow-x-auto rounded-xl bg-white shadow-sm">
          <table className="w-full min-w-[720px] text-left">
            <thead className="text-slate-600">
              <tr>
                <th className="p-3">Date</th>
                <th className="p-3">Shop</th>
                <th className="p-3">Category</th>
                <th className="p-3">Type</th>
                <th className="p-3 text-right">Amount</th>
                <th className="p-3"><span className="sr-only">Actions</span></th>
              </tr>
            </thead>
            <tbody>
              {transactions.map((transaction) => (
                <TransactionRow
                  key={transaction.id}
                  transaction={transaction}
                  onSaved={loadTransactions}
                />
              ))}
            </tbody>
          </table>
          {transactions.length === 0 && (
            <p className="p-6 text-center text-slate-600">No transactions yet. Paste an email to add one.</p>
          )}
        </div>
      </main>
    </div>
  )
}

export default Transactions