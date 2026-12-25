import { useState } from 'react'
import { Link, useNavigate } from 'react-router'
import { registerUser } from '../api'

function Register() {
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const navigate = useNavigate()

  async function handleSubmit(event: React.SubmitEvent) {
    event.preventDefault()
    setError('')

    try {
      await registerUser(fullName, email, password)
      navigate('/login')
    } catch (err) {
      setError((err as Error).message)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-100 p-4">
      <form onSubmit={handleSubmit} className="w-full max-w-sm rounded-xl bg-white p-8 shadow">
        <h1 className="text-2xl font-bold text-slate-900">Create your account</h1>

        <label htmlFor="fullName" className="mt-6 block font-medium">Full name</label>
        <input
          id="fullName"
          value={fullName}
          onChange={(e) => setFullName(e.target.value)}
          maxLength={100}
          required
          className="mt-1 w-full rounded-lg border border-slate-400 px-3 py-2"
        />

        <label htmlFor="email" className="mt-4 block font-medium">Email</label>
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
          minLength={8}
          maxLength={128}
          required
          className="mt-1 w-full rounded-lg border border-slate-400 px-3 py-2"
        />
        <p className="mt-1 text-sm text-slate-600">At least 8 characters</p>

        {error && <p role="alert" className="mt-4 text-red-700">{error}</p>}

        <button className="mt-6 w-full rounded-lg bg-blue-700 py-2 font-semibold text-white hover:bg-blue-800">
          Register
        </button>

        <p className="mt-4 text-center text-slate-600">
          Already have an account? <Link to="/login" className="text-blue-700 underline">Log in</Link>
        </p>
      </form>
    </div>
  )
}

export default Register