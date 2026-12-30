import { NavLink, useNavigate } from 'react-router'

const pages = [
  { name: 'Overview', path: '/dashboard' },
  { name: 'Transactions', path: '/transactions' },
  { name: 'Insights', path: '/insights' },
  { name: 'Settings', path: '/settings' },
]
const comingSoon = ['AI Investigator', 'Documents']


function Sidebar() {
  const navigate = useNavigate()

  function handleLogout() {
    localStorage.removeItem('token')
    navigate('/login')
  }

  return (
    <aside className="flex w-full flex-col bg-slate-900 p-4 text-white md:min-h-screen md:w-60">
      <p className="px-3 py-2 text-2xl font-bold">FinSight</p>
      <nav className="mt-4">
                {pages.map((page) => (
          <NavLink
            key={page.path}
            to={page.path}
            className={({ isActive }) =>
              isActive
                ? 'block rounded-lg bg-white px-3 py-2 font-semibold text-slate-900'
                : 'block rounded-lg px-3 py-2 text-slate-100 hover:bg-slate-800'
            }
          >
            {page.name}
          </NavLink>
        ))}
        {comingSoon.map((name) => (
          <p key={name} className="flex justify-between px-3 py-2 text-slate-300">
            {name} <span className="text-sm text-slate-400">Soon</span>
          </p>
        ))}
      </nav>

      <button
        onClick={handleLogout}
        className="mt-4 rounded-lg border border-slate-500 px-3 py-2 hover:bg-slate-800 md:mt-auto"
      >
        Log out
      </button>
    </aside>
  )
}

export default Sidebar