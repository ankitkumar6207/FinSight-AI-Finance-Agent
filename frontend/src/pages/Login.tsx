import { useState } from 'react'
import { GoogleLogin } from '@react-oauth/google'
import { Link, useNavigate } from 'react-router'
import { loginUser, loginWithGoogle } from '../api'

function Login() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const navigate = useNavigate()

  async function handleSubmit(event: React.SubmitEvent) {
    event.preventDefault()
    setError('')

    try {
      await loginUser(email, password)
      navigate('/dashboard')
    } catch (err) {
      setError((err as Error).message)
    }
  }

   async function handleGoogleLogin(credential = '') {
    setError('')

    try {
      await loginWithGoogle(credential)
      navigate('/dashboard')
    } catch (err) {
      setError((err as Error).message)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-100 p-4">
      <form onSubmit={handleSubmit} className="w-full max-w-sm rounded-xl bg-white p-8 shadow">
        <h1 className="text-2xl font-bold text-slate-900">Log in to FinSight</h1>

        <label htmlFor="email" className="mt-6 block font-medium">Email</label>
        <input
          id="email"
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
          className="mt-1 w-full rounded-lg border border-slate-400 px-3 py-2"
        />

        <label htmlFor="password" className="mt-4 block font-medium">Password</label>
        <input
          id="password"
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
          className="mt-1 w-full rounded-lg border border-slate-400 px-3 py-2"
        />

        {error && <p role="alert" className="mt-4 text-red-700">{error}</p>}

        <button className="mt-6 w-full rounded-lg bg-blue-700 py-2 font-semibold text-white hover:bg-blue-800">
          Log in
        </button>
        <p className="my-4 text-center text-slate-600">or</p>
        <GoogleLogin
          text="continue_with"
          width="320"
          onSuccess={(response) => handleGoogleLogin(response.credential)}
          onError={() => setError('Google login failed. Try again.')}
        />

        <p className="mt-4 text-center text-slate-600">
          New here? <Link to="/register" className="text-blue-700 underline">Create an account</Link>
        </p>
      </form>
    </div>
  )
}

export default Login