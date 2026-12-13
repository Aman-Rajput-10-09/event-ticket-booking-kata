import { useCallback, useEffect, useState } from 'react'
import {
  addEventSeats,
  createEvent,
  deleteEvent,
  searchEvents,
  updateEvent,
} from '../api/client'

const EMPTY_EVENT_FORM = {
  event_code: '',
  name: '',
  venue: '',
  category: '',
  date_time: '',
  ticket_price: '',
  seats_available: '',
}

function toLocalDateTimeInput(isoString) {
  const date = new Date(isoString)
  if (Number.isNaN(date.getTime())) return ''
  const pad = (n) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(
    date.getHours(),
  )}:${pad(date.getMinutes())}`
}

function toIsoString(localValue) {
  const date = new Date(localValue)
  return Number.isNaN(date.getTime()) ? localValue : date.toISOString()
}

export function AdminPage() {
  const [events, setEvents] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const [createForm, setCreateForm] = useState(EMPTY_EVENT_FORM)
  const [creating, setCreating] = useState(false)

  const [editingId, setEditingId] = useState(null)
  const [editForm, setEditForm] = useState(EMPTY_EVENT_FORM)
  const [savingEdit, setSavingEdit] = useState(false)

  const [seatInputs, setSeatInputs] = useState({})
  const [addingSeatsId, setAddingSeatsId] = useState(null)

  const [confirmDeleteId, setConfirmDeleteId] = useState(null)
  const [deletingId, setDeletingId] = useState(null)

  const loadEvents = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const data = await searchEvents()
      setEvents(Array.isArray(data) ? data : [])
    } catch (err) {
      setError(err.message || 'Failed to load events.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadEvents()
  }, [loadEvents])

  function buildPayload(form) {
    return {
      event_code: form.event_code.trim(),
      name: form.name.trim(),
      venue: form.venue.trim(),
      category: form.category.trim(),
      date_time: toIsoString(form.date_time),
      ticket_price: Number(form.ticket_price),
      seats_available: Number(form.seats_available),
    }
  }

  async function handleCreateSubmit(event) {
    event.preventDefault()
    if (creating) return
    setError('')
    setSuccess('')
    setCreating(true)
    try {
      await createEvent(buildPayload(createForm))
      setCreateForm(EMPTY_EVENT_FORM)
      setSuccess('Event created successfully.')
      await loadEvents()
    } catch (err) {
      setError(err.message || 'Failed to create event.')
    } finally {
      setCreating(false)
    }
  }

  function startEdit(evt) {
    setError('')
    setSuccess('')
    setEditingId(evt.id)
    setEditForm({
      event_code: evt.event_code,
      name: evt.name,
      venue: evt.venue,
      category: evt.category,
      date_time: toLocalDateTimeInput(evt.date_time),
      ticket_price: String(evt.ticket_price),
      seats_available: String(evt.seats_available),
    })
  }

  async function handleEditSubmit(event) {
    event.preventDefault()
    if (!editingId || savingEdit) return
    setError('')
    setSuccess('')
    setSavingEdit(true)
    try {
      await updateEvent(editingId, buildPayload(editForm))
      setEditingId(null)
      setEditForm(EMPTY_EVENT_FORM)
      setSuccess('Event updated successfully.')
      await loadEvents()
    } catch (err) {
      setError(err.message || 'Failed to update event.')
    } finally {
      setSavingEdit(false)
    }
  }

  async function handleAddSeats(eventId) {
    if (addingSeatsId) return
    setError('')
    setSuccess('')
    const seats = Number(seatInputs[eventId] ?? '1')
    if (!Number.isInteger(seats) || seats < 1) {
      setError('Seats to add must be a positive whole number.')
      return
    }
    setAddingSeatsId(eventId)
    try {
      await addEventSeats(eventId, seats)
      setSeatInputs((prev) => ({ ...prev, [eventId]: '1' }))
      setSuccess(`Added ${seats} seat(s).`)
      await loadEvents()
    } catch (err) {
      setError(err.message || 'Failed to add seats.')
    } finally {
      setAddingSeatsId(null)
    }
  }

  async function handleConfirmDelete(eventId) {
    if (deletingId) return
    setError('')
    setSuccess('')
    setDeletingId(eventId)
    try {
      await deleteEvent(eventId)
      setConfirmDeleteId(null)
      setSuccess('Event deleted.')
      await loadEvents()
    } catch (err) {
      setConfirmDeleteId(null)
      setError(err.message || 'Failed to delete event.')
    } finally {
      setDeletingId(null)
    }
  }

  return (
    <div className="space-y-6">
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h1 className="text-2xl font-bold text-slate-900">Admin Panel</h1>
        <p className="mt-1 text-sm text-slate-600">
          Create, update, delete events, and manage seat inventory.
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

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-lg font-bold text-slate-900">Create New Event</h2>
        <form
          onSubmit={handleCreateSubmit}
          className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4"
        >
          <div>
            <label htmlFor="create-code" className="block text-xs font-medium text-slate-700">
              Event Code
            </label>
            <input
              id="create-code"
              type="text"
              required
              value={createForm.event_code}
              onChange={(e) =>
                setCreateForm((prev) => ({ ...prev, event_code: e.target.value }))
              }
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>

          <div>
            <label htmlFor="create-name" className="block text-xs font-medium text-slate-700">
              Name
            </label>
            <input
              id="create-name"
              type="text"
              required
              value={createForm.name}
              onChange={(e) =>
                setCreateForm((prev) => ({ ...prev, name: e.target.value }))
              }
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>

          <div>
            <label htmlFor="create-venue" className="block text-xs font-medium text-slate-700">
              Venue
            </label>
            <input
              id="create-venue"
              type="text"
              required
              value={createForm.venue}
              onChange={(e) =>
                setCreateForm((prev) => ({ ...prev, venue: e.target.value }))
              }
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>

          <div>
            <label htmlFor="create-category" className="block text-xs font-medium text-slate-700">
              Category
            </label>
            <input
              id="create-category"
              type="text"
              required
              value={createForm.category}
              onChange={(e) =>
                setCreateForm((prev) => ({ ...prev, category: e.target.value }))
              }
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>

          <div>
            <label htmlFor="create-date" className="block text-xs font-medium text-slate-700">
              Date &amp; Time
            </label>
            <input
              id="create-date"
              type="datetime-local"
              required
              value={createForm.date_time}
              onChange={(e) =>
                setCreateForm((prev) => ({ ...prev, date_time: e.target.value }))
              }
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>

          <div>
            <label htmlFor="create-price" className="block text-xs font-medium text-slate-700">
              Ticket Price
            </label>
            <input
              id="create-price"
              type="number"
              min="0"
              step="0.01"
              required
              value={createForm.ticket_price}
              onChange={(e) =>
                setCreateForm((prev) => ({ ...prev, ticket_price: e.target.value }))
              }
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>

          <div>
            <label htmlFor="create-seats" className="block text-xs font-medium text-slate-700">
              Seats Available
            </label>
            <input
              id="create-seats"
              type="number"
              min="0"
              step="1"
              required
              value={createForm.seats_available}
              onChange={(e) =>
                setCreateForm((prev) => ({ ...prev, seats_available: e.target.value }))
              }
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>

          <div className="flex items-end">
            <button
              type="submit"
              disabled={creating}
              className="w-full rounded-md bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
            >
              {creating ? 'Creating...' : 'Create Event'}
            </button>
          </div>
        </form>
      </section>

      {editingId && (
        <section className="rounded-xl border border-indigo-200 bg-indigo-50/40 p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold text-slate-900">Edit Event</h2>
            <button
              type="button"
              onClick={() => setEditingId(null)}
              className="text-sm font-medium text-slate-600 hover:text-slate-900"
            >
              Cancel Edit
            </button>
          </div>

          <form
            onSubmit={handleEditSubmit}
            className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4"
          >
            <div>
              <label htmlFor="edit-code" className="block text-xs font-medium text-slate-700">
                Edit Code
              </label>
              <input
                id="edit-code"
                type="text"
                required
                value={editForm.event_code}
                onChange={(e) =>
                  setEditForm((prev) => ({ ...prev, event_code: e.target.value }))
                }
                className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm"
              />
            </div>

            <div>
              <label htmlFor="edit-name" className="block text-xs font-medium text-slate-700">
                Edit Name
              </label>
              <input
                id="edit-name"
                type="text"
                required
                value={editForm.name}
                onChange={(e) =>
                  setEditForm((prev) => ({ ...prev, name: e.target.value }))
                }
                className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm"
              />
            </div>

            <div>
              <label htmlFor="edit-venue" className="block text-xs font-medium text-slate-700">
                Edit Venue
              </label>
              <input
                id="edit-venue"
                type="text"
                required
                value={editForm.venue}
                onChange={(e) =>
                  setEditForm((prev) => ({ ...prev, venue: e.target.value }))
                }
                className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm"
              />
            </div>

            <div>
              <label htmlFor="edit-category" className="block text-xs font-medium text-slate-700">
                Edit Category
              </label>
              <input
                id="edit-category"
                type="text"
                required
                value={editForm.category}
                onChange={(e) =>
                  setEditForm((prev) => ({ ...prev, category: e.target.value }))
                }
                className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm"
              />
            </div>

            <div>
              <label htmlFor="edit-date" className="block text-xs font-medium text-slate-700">
                Edit Date &amp; Time
              </label>
              <input
                id="edit-date"
                type="datetime-local"
                required
                value={editForm.date_time}
                onChange={(e) =>
                  setEditForm((prev) => ({ ...prev, date_time: e.target.value }))
                }
                className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm"
              />
            </div>

            <div>
              <label htmlFor="edit-price" className="block text-xs font-medium text-slate-700">
                Edit Price
              </label>
              <input
                id="edit-price"
                type="number"
                min="0"
                step="0.01"
                required
                value={editForm.ticket_price}
                onChange={(e) =>
                  setEditForm((prev) => ({ ...prev, ticket_price: e.target.value }))
                }
                className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm"
              />
            </div>

            <div>
              <label htmlFor="edit-seats" className="block text-xs font-medium text-slate-700">
                Edit Seats
              </label>
              <input
                id="edit-seats"
                type="number"
                min="0"
                step="1"
                required
                value={editForm.seats_available}
                onChange={(e) =>
                  setEditForm((prev) => ({ ...prev, seats_available: e.target.value }))
                }
                className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm"
              />
            </div>

            <div className="flex items-end">
              <button
                type="submit"
                disabled={savingEdit}
                className="w-full rounded-md bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
              >
                {savingEdit ? 'Saving...' : 'Save Changes'}
              </button>
            </div>
          </form>
        </section>
      )}

      <section className="space-y-3">
        <h2 className="text-lg font-bold text-slate-900">Manage Events</h2>
        {loading ? (
          <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-600">
            Loading events...
          </div>
        ) : events.length === 0 ? (
          <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-600">
            No events available.
          </div>
        ) : (
          events.map((evt) => (
            <article
              key={evt.id}
              data-testid={`admin-event-${evt.id}`}
              className="flex flex-col justify-between gap-4 rounded-xl border border-slate-200 bg-white p-4 shadow-sm lg:flex-row lg:items-center"
            >
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-700">
                    {evt.event_code}
                  </span>
                  <h3 className="text-base font-bold text-slate-900">{evt.name}</h3>
                </div>
                <p className="mt-1 text-sm text-slate-600">
                  {evt.venue} · {evt.category} · ${Number(evt.ticket_price).toFixed(2)} ·{' '}
                  <span className="font-medium">{evt.seats_available} seats</span>
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <label htmlFor={`add-seats-${evt.id}`} className="sr-only">
                  Add seats
                </label>
                <input
                  id={`add-seats-${evt.id}`}
                  aria-label="Add seats"
                  type="number"
                  min="1"
                  step="1"
                  value={seatInputs[evt.id] ?? '1'}
                  onChange={(e) =>
                    setSeatInputs((prev) => ({ ...prev, [evt.id]: e.target.value }))
                  }
                  className="w-20 rounded-md border border-slate-300 px-2.5 py-1.5 text-sm"
                />
                <button
                  type="button"
                  disabled={addingSeatsId === evt.id}
                  onClick={() => handleAddSeats(evt.id)}
                  className="rounded-md border border-indigo-300 bg-indigo-50 px-3 py-1.5 text-sm font-medium text-indigo-700 hover:bg-indigo-100 disabled:opacity-60"
                >
                  {addingSeatsId === evt.id ? 'Adding...' : 'Add Seats'}
                </button>

                <button
                  type="button"
                  onClick={() => startEdit(evt)}
                  className="rounded-md border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-100"
                >
                  Edit
                </button>

                {confirmDeleteId === evt.id ? (
                  <>
                    <button
                      type="button"
                      disabled={deletingId === evt.id}
                      onClick={() => handleConfirmDelete(evt.id)}
                      className="rounded-md bg-rose-600 px-3 py-1.5 text-sm font-semibold text-white hover:bg-rose-700 disabled:opacity-60"
                    >
                      {deletingId === evt.id ? 'Deleting...' : 'Confirm Delete'}
                    </button>
                    <button
                      type="button"
                      onClick={() => setConfirmDeleteId(null)}
                      className="rounded-md border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-100"
                    >
                      Cancel
                    </button>
                  </>
                ) : (
                  <button
                    type="button"
                    onClick={() => setConfirmDeleteId(evt.id)}
                    className="rounded-md border border-rose-300 bg-rose-50 px-3 py-1.5 text-sm font-medium text-rose-700 hover:bg-rose-100"
                  >
                    Delete
                  </button>
                )}
              </div>
            </article>
          ))
        )}
      </section>
    </div>
  )
}
