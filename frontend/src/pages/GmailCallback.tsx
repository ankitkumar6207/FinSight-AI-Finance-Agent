import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router'
import { connectGmail } from '../api'

// Google sends the user here after they click Allow or Cancel
function GmailCallback() {
  const [error, setError] = useState('')
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const started = useRef(false)

  const code = params.get('code')
  const state = params.get('state')

  useEffect(() => {
    // The code works only once, so we must not send it twice
    if (!code || !state || started.current) return
    started.current = true

    connectGmail(code, state)
      .then(() => navigate('/settings', { replace: true }))
      .catch((err) => setError(err.message))
  }, [code, state, navigate])

  const message = !code || !state ? 'Gmail was not connected.' : error

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-slate-100 p-4 text-center">
      {message ? (
        <>
          <p role="alert" className="text-lg text-red-700">{message}</p>
          <Link to="/settings" className="mt-4 text-blue-700 underline">Back to Settings</Link>
        </>
      ) : (
        <p className="text-lg">Connecting your Gmail...</p>
      )}
    </div>
  )
}

export default GmailCallback