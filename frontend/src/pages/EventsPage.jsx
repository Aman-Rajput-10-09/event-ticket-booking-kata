import { useCallback, useEffect, useState } from 'react'
import { bookTickets, listUpcomingEvents, searchEvents } from '../api/client'

const EMPTY_FILTERS = {
  name: '',
  venue: '',
  category: '',
  date_from: '',
  date_to: '',
  min_price: '',
  max_price: '',
}

function toIsoOrEmpty(localDateTime) {
  if (!localDateTime) return ''
  const parsed = new Date(localDateTime)
  return Number.isNaN(parsed.getTime()) ? '' : parsed.toISOString()
}

function formatDateTime(isoString) {
  const date = new Date(isoString)
  if (Number.isNaN(date.getTime())) return isoString
  return date.toLocaleString()
}

export function EventsPage() {
  const [events, setEvents] = useState([])
  const [filters, setFilters] = useState(EMPTY_FILTERS)
  const [activeFilters, setActiveFilters] = useState(null)
  const [ticketCounts, setTicketCounts] = useState({})
  const [loading, setLoading] = useState(true)
  const [bookingEventId, setBookingEventId] = useState(null)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const fetchEvents = useCallback(async (searchParams = null) => {
    setLoading(true)
    setError('')
    try {
      const data = searchParams
        ? await searchEvents(searchParams)
        : await listUpcomingEvents()
      setEvents(Array.isArray(data) ? data : [])
    } catch (err) {
      setError(err.message || 'Failed to load events.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchEvents(null)
  }, [fetchEvents])

  function handleFilterChange(field, value) {
    setFilters((prev) => ({ ...prev, [field]: value }))
  }

  async function handleSearch(event) {
    event.preventDefault()
    setSuccess('')
    const serialized = {
      name: filters.name,
      venue: filters.venue,
      category: filters.category,
      date_from: toIsoOrEmpty(filters.date_from),
      date_to: toIsoOrEmpty(filters.date_to),
      min_price: filters.min_price,
      max_price: filters.max_price,
    }
    setActiveFilters(serialized)
    await fetchEvents(serialized)
  }

  async function handleClearFilters() {
    setFilters(EMPTY_FILTERS)
    setActiveFilters(null)
    setSuccess('')
    await fetchEvents(null)
  }

  async function handleBook(evt) {
    setError('')
    setSuccess('')
    const rawCount = ticketCounts[evt.id] ?? '1'
    const count = Number(rawCount)

    if (!Number.isInteger(count) || count < 1) {
      setError('Please enter a whole number of tickets (at least 1).')
      return
    }

    setBookingEventId(evt.id)
    try {
      await bookTickets(evt.id, count)
      setSuccess(`Booked ${count} ticket(s) for ${evt.name}.`)
      setTicketCounts((prev) => ({ ...prev, [evt.id]: '1' }))
      await fetchEvents(activeFilters)
    } catch (err) {
      setError(err.message || 'Unable to complete booking.')
    } finally {
      setBookingEventId(null)
    }
  }

  return (
    <div className="space-y-6">
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h1 className="text-2xl font-bold text-slate-900">Upcoming Events</h1>
        <p className="mt-1 text-sm text-slate-600">
          Browse upcoming events, filter by details or price, and book tickets.
        </p>

        <form
          onSubmit={handleSearch}
          className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4"
        >
          <div>
            <label htmlFor="filter-name" className="block text-xs font-medium text-slate-700">
              Event Name
            </label>
            <input
              id="filter-name"
              type="text"
              value={filters.name}
              onChange={(e) => handleFilterChange('name', e.target.value)}
              placeholder="e.g. Rock"
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>

          <div>
            <label htmlFor="filter-venue" className="block text-xs font-medium text-slate-700">
              Venue
            </label>
            <input
              id="filter-venue"
              type="text"
              value={filters.venue}
              onChange={(e) => handleFilterChange('venue', e.target.value)}
              placeholder="e.g. Main Arena"
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>

          <div>
            <label htmlFor="filter-category" className="block text-xs font-medium text-slate-700">
              Category
            </label>
            <input
              id="filter-category"
              type="text"
              value={filters.category}
              onChange={(e) => handleFilterChange('category', e.target.value)}
              placeholder="e.g. Music"
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>

          <div>
            <label htmlFor="filter-date-from" className="block text-xs font-medium text-slate-700">
              From Date
            </label>
            <input
              id="filter-date-from"
              type="datetime-local"
              value={filters.date_from}
              onChange={(e) => handleFilterChange('date_from', e.target.value)}
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>

          <div>
            <label htmlFor="filter-date-to" className="block text-xs font-medium text-slate-700">
              To Date
            </label>
            <input
              id="filter-date-to"
              type="datetime-local"
              value={filters.date_to}
              onChange={(e) => handleFilterChange('date_to', e.target.value)}
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>

          <div>
            <label htmlFor="filter-min-price" className="block text-xs font-medium text-slate-700">
              Min Price ($)
            </label>
            <input
              id="filter-min-price"
              type="number"
              min="0"
              step="0.01"
              value={filters.min_price}
              onChange={(e) => handleFilterChange('min_price', e.target.value)}
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>

          <div>
            <label htmlFor="filter-max-price" className="block text-xs font-medium text-slate-700">
              Max Price ($)
            </label>
            <input
              id="filter-max-price"
              type="number"
              min="0"
              step="0.01"
              value={filters.max_price}
              onChange={(e) => handleFilterChange('max_price', e.target.value)}
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>

          <div className="flex items-end gap-2">
            <button
              type="submit"
              className="flex-1 rounded-md bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
            >
              Search
            </button>
            <button
              type="button"
              onClick={handleClearFilters}
              className="rounded-md border border-slate-300 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
            >
              Clear
            </button>
          </div>
        </form>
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
          Loading events...
        </div>
      ) : events.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-600">
          {activeFilters ? 'No events match your filters.' : 'No upcoming events found.'}
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          {events.map((evt) => {
            const isSoldOut = evt.seats_available <= 0
            const hasStarted = new Date(evt.date_time).getTime() <= Date.now()
            const isPending = bookingEventId === evt.id
            const disabled = isSoldOut || hasStarted || isPending

            let buttonLabel = 'Book'
            if (isPending) buttonLabel = 'Booking...'
            else if (hasStarted) buttonLabel = 'Event Started'
            else if (isSoldOut) buttonLabel = 'Sold Out'

            return (
              <article
                key={evt.id}
                data-testid={`event-card-${evt.id}`}
                className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-700">
                      {evt.event_code}
                    </span>
                    <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-medium text-indigo-700">
                      {evt.category}
                    </span>
                  </div>

                  <h2 className="mt-3 text-lg font-bold text-slate-900">{evt.name}</h2>
                  <p className="mt-1 text-sm text-slate-600">{evt.venue}</p>
                  <p className="mt-1 text-xs text-slate-500">{formatDateTime(evt.date_time)}</p>

                  <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3 text-sm">
                    <span className="font-semibold text-slate-900">
                      ${Number(evt.ticket_price).toFixed(2)}
                    </span>
                    <span
                      className={`font-medium ${
                        isSoldOut ? 'text-rose-600' : 'text-emerald-700'
                      }`}
                    >
                      {evt.seats_available} seats left
                    </span>
                  </div>
                </div>

                <div className="mt-4 flex items-center gap-2">
                  <label htmlFor={`tickets-${evt.id}`} className="sr-only">
                    Tickets
                  </label>
                  <input
                    id={`tickets-${evt.id}`}
                    aria-label="Tickets"
                    type="number"
                    min="1"
                    step="1"
                    disabled={disabled}
                    value={ticketCounts[evt.id] ?? '1'}
                    onChange={(e) =>
                      setTicketCounts((prev) => ({ ...prev, [evt.id]: e.target.value }))
                    }
                    className="w-20 rounded-md border border-slate-300 px-2.5 py-1.5 text-sm disabled:bg-slate-100"
                  />
                  <button
                    type="button"
                    disabled={disabled}
                    onClick={() => handleBook(evt)}
                    className="flex-1 rounded-md bg-indigo-600 px-3 py-1.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-300 disabled:text-slate-600"
                  >
                    {buttonLabel}
                  </button>
                </div>
              </article>
            )
          })}
        </div>
      )}
    </div>
  )
}
