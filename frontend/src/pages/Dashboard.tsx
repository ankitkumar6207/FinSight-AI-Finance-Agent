import { Navigate } from 'react-router'

function Dashboard() {
  const token = localStorage.getItem('token')

  if (!token) {
    return <Navigate to="/login" />
  }

  return <h1 className="p-8 text-2xl font-bold">You're logged in</h1>
}

export default Dashboard