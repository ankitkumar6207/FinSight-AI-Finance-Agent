import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router'
import { getProfile } from '../api'
import Sidebar from '../components/Sidebar'

const cards = ['Income', 'Expenses', 'Net cash flow', 'Recurring payments']

function Dashboard() {
  const [name, setName] = useState('')
  const [error, setError] = useState('')
  const navigate = useNavigate()

  useEffect(() => {
    getProfile()
      .then((user) => setName(user.full_name))
      .catch((err) => {
        if (localStorage.getItem('token')) {
          setError(err.message)
        } else {
          navigate('/login')
        }
      })
  }, [navigate])

  if (error) {
    return <p role="alert" className="p-8 text-red-700">{error}</p>
  }
  if (!name) {
    return <p className="p-8">Loading...</p>
  }

  return (
    <div className="min-h-screen bg-slate-100 md:flex">
      <Sidebar />

      <main className="flex-1 p-6 md:p-10">
        <h1 className="text-3xl font-bold text-slate-900">Welcome, {name}</h1>
        <p className="mt-1 text-slate-600">Here is your money at a glance.</p>

        <div className="mt-8 grid grid-cols-2 gap-4 lg:grid-cols-4">
          {cards.map((card) => (
            <div key={card} className="rounded-xl bg-white p-5 shadow-sm">
              <p className="text-slate-600">{card}</p>
              <p className="mt-1 text-2xl font-bold text-slate-900">₹0</p>
            </div>
          ))}
        </div>

        <div className="mt-6 rounded-xl bg-white p-10 text-center shadow-sm">
          <h2 className="text-xl font-semibold text-slate-900">No transactions yet</h2>
          <p className="mt-2 text-slate-600">
            Once Gmail is connected, your transactions and charts will show here.
          </p>
        </div>
      </main>
    </div>
  )
}

export default Dashboard