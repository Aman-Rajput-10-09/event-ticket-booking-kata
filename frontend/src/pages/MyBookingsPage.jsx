import { useCallback, useEffect, useState } from 'react'
import { Calendar, Clock, MapPin, Ticket, TicketCheck, XCircle } from 'lucide-react'
import { cancelBooking, getMyBookings, searchEvents } from '../api/client'
import { Alert } from '../components/ui/Alert'
import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { Card } from '../components/ui/Card'
import { EmptyState } from '../components/ui/EmptyState'

function formatDateTime(isoString) {
  const date = new Date(isoString)
  if (Number.isNaN(date.getTime())) return isoString
  return date.toLocaleString(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  })
}

export function MyBookingsPage() {
  const [bookings, setBookings] = useState([])
  const [eventsById, setEventsById] = useState({})
  const [loading, setLoading] = useState(true)
  const [cancellingId, setCancellingId] = useState(null)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [now] = useState(() => Date.now())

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
      <Card className="p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">My Bookings</h1>
            <p className="mt-1 text-sm text-slate-500">
              Review your ticket bookings and cancel confirmed bookings before an event starts.
            </p>
          </div>
          {!loading && (
            <Badge variant="slate" className="px-3 py-1">
              {bookings.length} {bookings.length === 1 ? 'booking' : 'bookings'}
            </Badge>
          )}
        </div>
      </Card>

      {error && <Alert variant="error">{error}</Alert>}
      {success && <Alert variant="success">{success}</Alert>}

      {loading ? (
        <Card className="p-12 text-center text-sm text-slate-500">Loading bookings...</Card>
      ) : bookings.length === 0 ? (
        <EmptyState
          icon={TicketCheck}
          title="You have no bookings yet."
          description="Browse upcoming events to reserve your tickets."
        />
      ) : (
        <div className="space-y-4">
          {bookings.map((booking) => {
            const matchedEvent = eventsById[booking.event_id]
            const eventHasNotStarted =
              matchedEvent &&
              new Date(matchedEvent.date_time).getTime() > now
            const canCancel =
              booking.status === 'confirmed' && Boolean(eventHasNotStarted)
            const isPending = cancellingId === booking.id

            return (
              <article
                key={booking.id}
                data-testid={`booking-card-${booking.id}`}
                className="flex flex-col justify-between gap-4 rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs sm:flex-row sm:items-center"
              >
                <div className="space-y-2">
                  <div className="flex flex-wrap items-center gap-2.5">
                    <h2 className="text-lg font-semibold tracking-tight text-slate-900">
                      {matchedEvent ? matchedEvent.name : `Event ${booking.event_id}`}
                    </h2>
                    <Badge
                      variant={booking.status === 'confirmed' ? 'emerald' : 'slate'}
                      className="capitalize"
                    >
                      {booking.status}
                    </Badge>
                  </div>

                  {matchedEvent && (
                    <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-slate-600">
                      <span className="font-mono text-xs font-semibold text-slate-500">
                        {matchedEvent.event_code}
                      </span>
                      <span className="inline-flex items-center gap-1.5">
                        <MapPin className="h-3.5 w-3.5 text-slate-400" aria-hidden="true" />
                        {matchedEvent.venue}
                      </span>
                      <span className="inline-flex items-center gap-1.5">
                        <Calendar className="h-3.5 w-3.5 text-slate-400" aria-hidden="true" />
                        {formatDateTime(matchedEvent.date_time)}
                      </span>
                    </div>
                  )}

                  <div className="flex flex-wrap items-center gap-x-5 gap-y-1 pt-0.5 text-sm text-slate-700">
                    <span className="inline-flex items-center gap-1.5">
                      <Ticket className="h-4 w-4 text-indigo-500" aria-hidden="true" />
                      <span>
                        {booking.tickets} {booking.tickets === 1 ? 'ticket' : 'tickets'} · Total:{' '}
                        <strong className="font-semibold text-slate-900">
                          ${Number(booking.total_price).toFixed(2)}
                        </strong>
                      </span>
                    </span>
                    <span className="inline-flex items-center gap-1.5 text-xs text-slate-500">
                      <Clock className="h-3.5 w-3.5 text-slate-400" aria-hidden="true" />
                      Booked at: {formatDateTime(booking.booked_at)}
                    </span>
                  </div>
                </div>

                {canCancel && (
                  <Button
                    type="button"
                    variant="softRose"
                    disabled={isPending}
                    onClick={() => handleCancel(booking.id)}
                    className="shrink-0"
                  >
                    <XCircle className="h-4 w-4" aria-hidden="true" />
                    <span>{isPending ? 'Cancelling...' : 'Cancel Booking'}</span>
                  </Button>
                )}
              </article>
            )
          })}
        </div>
      )}
    </div>
  )
}
