import { useState } from 'react'
import { Link, NavLink } from 'react-router-dom'
import {
  Calendar,
  LogOut,
  Menu,
  ShieldCheck,
  Ticket,
  TicketCheck,
  X,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { Badge } from './ui/Badge'

function navLinkClass({ isActive }) {
  return `inline-flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
    isActive
      ? 'bg-indigo-600 text-white shadow-xs'
      : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
  }`
}

export function Navbar() {
  const { isAuthenticated, isAdmin, user, logout } = useAuth()
  const [menuOpen, setMenuOpen] = useState(false)

  return (
    <header className="sticky top-0 z-30 border-b border-slate-200/90 bg-white/95 backdrop-blur-xs">
      <nav className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3 sm:px-6 lg:px-8">
        <Link
          to={isAuthenticated ? '/events' : '/login'}
          className="flex items-center gap-2.5 text-lg font-bold tracking-tight text-slate-900"
        >
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600 text-white shadow-xs">
            <Ticket className="h-4 w-4" aria-hidden="true" />
          </span>
          <span>TicketHub</span>
        </Link>

        <button
          type="button"
          aria-label="Toggle navigation"
          aria-expanded={menuOpen}
          onClick={() => setMenuOpen((prev) => !prev)}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50 md:hidden"
        >
          {menuOpen ? (
            <X className="h-4 w-4" aria-hidden="true" />
          ) : (
            <Menu className="h-4 w-4" aria-hidden="true" />
          )}
          <span>Menu</span>
        </button>

        <div
          className={`${
            menuOpen ? 'flex' : 'hidden'
          } w-full flex-col gap-2 border-t border-slate-100 pt-3 md:flex md:w-auto md:flex-row md:items-center md:border-t-0 md:pt-0`}
        >
          {isAuthenticated ? (
            <>
              <NavLink to="/events" className={navLinkClass}>
                <Calendar className="h-4 w-4" aria-hidden="true" />
                <span>Events</span>
              </NavLink>
              <NavLink to="/bookings" className={navLinkClass}>
                <TicketCheck className="h-4 w-4" aria-hidden="true" />
                <span>My Bookings</span>
              </NavLink>
              {isAdmin && (
                <NavLink to="/admin" className={navLinkClass}>
                  <ShieldCheck className="h-4 w-4" aria-hidden="true" />
                  <span>Admin</span>
                </NavLink>
              )}

              <div className="flex items-center justify-between gap-2 pt-2 md:ml-2 md:border-l md:border-slate-200 md:pl-4 md:pt-0">
                <Badge variant={isAdmin ? 'indigo' : 'slate'} className="uppercase tracking-wide">
                  {user?.role}
                </Badge>
                <button
                  type="button"
                  onClick={logout}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 transition-colors hover:bg-slate-50 hover:text-slate-900"
                >
                  <LogOut className="h-4 w-4 text-slate-500" aria-hidden="true" />
                  <span>Logout</span>
                </button>
              </div>
            </>
          ) : (
            <>
              <NavLink to="/login" className={navLinkClass}>
                Login
              </NavLink>
              <NavLink to="/register" className={navLinkClass}>
                Register
              </NavLink>
            </>
          )}
        </div>
      </nav>
    </header>
  )
}
