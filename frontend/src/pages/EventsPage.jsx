import { useCallback, useEffect, useState } from 'react'
import { Calendar, MapPin, RotateCcw, Search, Ticket, Users } from 'lucide-react'
import { bookTickets, listUpcomingEvents, searchEvents } from '../api/client'
import { Alert } from '../components/ui/Alert'
import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { Card } from '../components/ui/Card'
import { EmptyState } from '../components/ui/EmptyState'
import { FormField, inputBaseClass } from '../components/ui/FormField'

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
  return date.toLocaleString(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  })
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
  const [now] = useState(() => Date.now())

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
      <Card className="p-6">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-100 pb-5">
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">Upcoming Events</h1>
            <p className="mt-1 text-sm text-slate-500">
              Browse upcoming events, filter by details or price, and book tickets.
            </p>
          </div>
          {!loading && (
            <Badge variant="slate" className="px-3 py-1">
              {events.length} {events.length === 1 ? 'event' : 'events'}
            </Badge>
          )}
        </div>

        <form
          onSubmit={handleSearch}
          className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4"
        >
          <FormField id="filter-name" label="Event Name">
            <input
              id="filter-name"
              type="text"
              value={filters.name}
              onChange={(e) => handleFilterChange('name', e.target.value)}
              placeholder="e.g. Rock"
              className={inputBaseClass}
            />
          </FormField>

          <FormField id="filter-venue" label="Venue">
            <input
              id="filter-venue"
              type="text"
              value={filters.venue}
              onChange={(e) => handleFilterChange('venue', e.target.value)}
              placeholder="e.g. Main Arena"
              className={inputBaseClass}
            />
          </FormField>

          <FormField id="filter-category" label="Category">
            <input
              id="filter-category"
              type="text"
              value={filters.category}
              onChange={(e) => handleFilterChange('category', e.target.value)}
              placeholder="e.g. Music"
              className={inputBaseClass}
            />
          </FormField>

          <FormField id="filter-date-from" label="From Date">
            <input
              id="filter-date-from"
              type="datetime-local"
              value={filters.date_from}
              onChange={(e) => handleFilterChange('date_from', e.target.value)}
              className={inputBaseClass}
            />
          </FormField>

          <FormField id="filter-date-to" label="To Date">
            <input
              id="filter-date-to"
              type="datetime-local"
              value={filters.date_to}
              onChange={(e) => handleFilterChange('date_to', e.target.value)}
              className={inputBaseClass}
            />
          </FormField>

          <FormField id="filter-min-price" label="Min Price ($)">
            <input
              id="filter-min-price"
              type="number"
              min="0"
              step="0.01"
              placeholder="0.00"
              value={filters.min_price}
              onChange={(e) => handleFilterChange('min_price', e.target.value)}
              className={inputBaseClass}
            />
          </FormField>

          <FormField id="filter-max-price" label="Max Price ($)">
            <input
              id="filter-max-price"
              type="number"
              min="0"
              step="0.01"
              placeholder="500.00"
              value={filters.max_price}
              onChange={(e) => handleFilterChange('max_price', e.target.value)}
              className={inputBaseClass}
            />
          </FormField>

          <div className="flex items-end gap-2">
            <Button type="submit" className="flex-1">
              <Search className="h-4 w-4" aria-hidden="true" />
              <span>Search</span>
            </Button>
            <Button type="button" variant="secondary" onClick={handleClearFilters}>
              <RotateCcw className="h-4 w-4 text-slate-500" aria-hidden="true" />
              <span>Clear</span>
            </Button>
          </div>
        </form>
      </Card>

      {error && <Alert variant="error">{error}</Alert>}
      {success && <Alert variant="success">{success}</Alert>}

      {loading ? (
        <Card className="p-12 text-center text-sm text-slate-500">Loading events...</Card>
      ) : events.length === 0 ? (
        <EmptyState
          icon={Calendar}
          title={activeFilters ? 'No events match your filters.' : 'No upcoming events found.'}
          description={
            activeFilters
              ? 'Try adjusting or clearing your search filters to see more events.'
              : 'Check back soon for newly scheduled events.'
          }
        />
      ) : (
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-3">
          {events.map((evt) => {
            const isSoldOut = evt.seats_available <= 0
            const hasStarted = new Date(evt.date_time).getTime() <= now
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
                className="flex flex-col justify-between rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs transition-shadow hover:shadow-md"
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <Badge variant="slate" className="font-mono text-[11px]">
                      {evt.event_code}
                    </Badge>
                    <Badge variant="indigo">{evt.category}</Badge>
                  </div>

                  <h2 className="mt-3.5 text-lg font-semibold tracking-tight text-slate-900">
                    {evt.name}
                  </h2>

                  <div className="mt-3 space-y-2 text-sm text-slate-600">
                    <div className="flex items-center gap-2">
                      <MapPin className="h-4 w-4 shrink-0 text-slate-400" aria-hidden="true" />
                      <span>{evt.venue}</span>
                    </div>
                    <div className="flex items-center gap-2 text-xs text-slate-500">
                      <Calendar className="h-4 w-4 shrink-0 text-slate-400" aria-hidden="true" />
                      <span>{formatDateTime(evt.date_time)}</span>
                    </div>
                  </div>

                  <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3.5">
                    <div>
                      <p className="text-xs text-slate-500">Price per ticket</p>
                      <p className="text-lg font-bold tracking-tight text-slate-900">
                        ${Number(evt.ticket_price).toFixed(2)}
                      </p>
                    </div>
                    <Badge variant={isSoldOut ? 'rose' : 'emerald'}>
                      <Users className="h-3 w-3" aria-hidden="true" />
                      <span>{evt.seats_available} seats left</span>
                    </Badge>
                  </div>
                </div>

                <div className="mt-4 flex items-center gap-2 border-t border-slate-100 pt-4">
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
                    className="w-20 rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-center text-sm font-medium text-slate-900 focus:border-indigo-600 focus:outline-none focus:ring-2 focus:ring-indigo-600/15 disabled:bg-slate-100 disabled:text-slate-400"
                  />
                  <Button
                    type="button"
                    disabled={disabled}
                    onClick={() => handleBook(evt)}
                    className="flex-1"
                  >
                    <Ticket className="h-4 w-4" aria-hidden="true" />
                    <span>{buttonLabel}</span>
                  </Button>
                </div>
              </article>
            )
          })}
        </div>
      )}
    </div>
  )
}
