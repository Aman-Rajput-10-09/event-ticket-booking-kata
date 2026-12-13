import { useAuth } from '../context/AuthContext'

export function EventsPlaceholderPage() {
  const { user } = useAuth()
  return (
    <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h1 className="text-2xl font-bold text-slate-900">Upcoming Events</h1>
      <p className="mt-2 text-sm text-slate-600">
        Signed in as <span className="font-medium">{user?.sub}</span> ({user?.role}).
        The events dashboard will be built in Phase 4.2.
      </p>
    </section>
  )
}

export function MyBookingsPlaceholderPage() {
  return (
    <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h1 className="text-2xl font-bold text-slate-900">My Bookings</h1>
      <p className="mt-2 text-sm text-slate-600">
        Your ticket bookings will appear here in Phase 4.2.
      </p>
    </section>
  )
}

export function AdminPlaceholderPage() {
  return (
    <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h1 className="text-2xl font-bold text-slate-900">Admin Panel</h1>
      <p className="mt-2 text-sm text-slate-600">
        Event management and seat inventory tools will be built in Phase 4.2.
      </p>
    </section>
  )
}
