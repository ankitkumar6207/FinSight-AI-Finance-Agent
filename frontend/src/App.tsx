import { useEffect, useState } from 'react'

function App() {
  const [status, setStatus] = useState('Checking...')

  useEffect(() => {
    fetch('/api/health')
      .then((response) => {
        setStatus(response.ok ? 'Connected' : 'Not connected')
      })
      .catch(() => setStatus('Not connected'))
  }, [])

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-slate-900 text-white">
      <h1 className="text-5xl font-bold">FinSight</h1>
      <p className="mt-4 text-slate-300">Understand where your money goes</p>
      <p className="mt-8 rounded-lg bg-slate-800 px-4 py-2">Backend: {status}</p>
    </div>
  )
}

export default App