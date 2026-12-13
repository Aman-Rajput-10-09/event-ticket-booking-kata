import { useCallback, useEffect, useState } from 'react'
import { cancelBooking, getMyBookings, searchEvents } from '../api/client'

function formatDateTime(isoString) {
  const date = new Date(isoString)
  if (Number.isNaN(date.getTime())) return isoString
  return date.toLocaleString()
}

export function MyBookingsPage() {
  const [bookings, setBookings] = useState([])
  const [eventsById, setEventsById] = useState({})
  const [loading, setLoading] = useState(true)
  const [cancellingId, setCancellingId] = useState(null)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const loadBookings = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const [bookingsData, eventsData] = await Promise.all([
        getMyBookings(),
        searchEvents(),
      ])
      const eventMap = {}
      if (Array.isArray(eventsData)) {
        for (const evt of eventsData) {
          eventMap[evt.id] = evt
        }
      }
      setEventsById(eventMap)
      setBookings(Array.isArray(bookingsData) ? bookingsData : [])
    } catch (err) {
      setError(err.message || 'Failed to load bookings.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadBookings()
  }, [loadBookings])

  async function handleCancel(bookingId) {
    setError('')
    setSuccess('')
    setCancellingId(bookingId)
    try {
      const updated = await cancelBooking(bookingId)
      setBookings((prev) =>
        prev.map((item) => (item.id === bookingId ? updated : item)),
      )
      setSuccess('Booking cancelled.')
    } catch (err) {
      setError(err.message || 'Unable to cancel booking.')
    } finally {
      setCancellingId(null)
    }
  }

  return (
    <div className="space-y-6">
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h1 className="text-2xl font-bold text-slate-900">My Bookings</h1>
        <p className="mt-1 text-sm text-slate-600">
          Review your ticket bookings and cancel confirmed bookings before an event starts.
        </p>
      </section>

      {error && (
        <div
          role="alert"
          className="rounded-md border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700"
        >
          {error}
        </div>
      )}

      {success && (
        <div
          role="status"
          className="rounded-md border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800"
        >
          {success}
        </div>
      )}

      {loading ? (
        <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-600">
          Loading bookings...
        </div>
      ) : bookings.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-600">
          You have no bookings yet.
        </div>
      ) : (
        <div className="space-y-4">
          {bookings.map((booking) => {
            const matchedEvent = eventsById[booking.event_id]
            const eventHasNotStarted =
              matchedEvent &&
              new Date(matchedEvent.date_time).getTime() > Date.now()
            const canCancel =
              booking.status === 'confirmed' && Boolean(eventHasNotStarted)
            const isPending = cancellingId === booking.id

            return (
              <article
                key={booking.id}
                data-testid={`booking-card-${booking.id}`}
                className="flex flex-col justify-between gap-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm sm:flex-row sm:items-center"
              >
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="text-lg font-bold text-slate-900">
                      {matchedEvent ? matchedEvent.name : `Event ${booking.event_id}`}
                    </h2>
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                        booking.status === 'confirmed'
                          ? 'bg-emerald-100 text-emerald-800'
                          : 'bg-slate-200 text-slate-700'
                      }`}
                    >
                      {booking.status}
                    </span>
                  </div>

                  {matchedEvent && (
                    <p className="text-sm text-slate-600">
                      {matchedEvent.event_code} · {matchedEvent.venue} ·{' '}
                      {formatDateTime(matchedEvent.date_time)}
                    </p>
                  )}

                  <p className="text-sm text-slate-700">
                    {booking.tickets} {booking.tickets === 1 ? 'ticket' : 'tickets'} · Total:{' '}
                    <span className="font-semibold">
                      ${Number(booking.total_price).toFixed(2)}
                    </span>
                  </p>
                  <p className="text-xs text-slate-500">
                    Booked at: {formatDateTime(booking.booked_at)}
                  </p>
                </div>

                {canCancel && (
                  <button
                    type="button"
                    disabled={isPending}
                    onClick={() => handleCancel(booking.id)}
                    className="rounded-md border border-rose-300 bg-rose-50 px-4 py-2 text-sm font-semibold text-rose-700 hover:bg-rose-100 disabled:opacity-60"
                  >
                    {isPending ? 'Cancelling...' : 'Cancel Booking'}
                  </button>
                )}
              </article>
            )
          })}
        </div>
      )}
    </div>
  )
}
