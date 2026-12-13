import { useCallback, useEffect, useState } from 'react'
import {
  Calendar,
  MapPin,
  Pencil,
  Plus,
  PlusCircle,
  ShieldCheck,
  Trash2,
  Users,
  X,
} from 'lucide-react'
import {
  addEventSeats,
  createEvent,
  deleteEvent,
  searchEvents,
  updateEvent,
} from '../api/client'
import { Alert } from '../components/ui/Alert'
import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { Card, CardHeader } from '../components/ui/Card'
import { EmptyState } from '../components/ui/EmptyState'
import { FormField, inputBaseClass } from '../components/ui/FormField'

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
      <Card className="p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="flex items-start gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600 ring-1 ring-indigo-100">
              <ShieldCheck className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <h1 className="text-2xl font-bold tracking-tight text-slate-900">Admin Panel</h1>
              <p className="mt-0.5 text-sm text-slate-500">
                Create, update, delete events, and manage seat inventory.
              </p>
            </div>
          </div>
          {!loading && (
            <Badge variant="indigo" className="px-3 py-1">
              {events.length} {events.length === 1 ? 'total event' : 'total events'}
            </Badge>
          )}
        </div>
      </Card>

      {error && <Alert variant="error">{error}</Alert>}
      {success && <Alert variant="success">{success}</Alert>}

      <Card className="p-6">
        <CardHeader
          title="Create New Event"
          description="Publish a new event to make it discoverable and bookable."
          className="border-b border-slate-100 pb-4"
        />

        <form
          onSubmit={handleCreateSubmit}
          className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4"
        >
          <FormField id="create-code" label="Event Code">
            <input
              id="create-code"
              type="text"
              required
              placeholder="CONF-01"
              value={createForm.event_code}
              onChange={(e) =>
                setCreateForm((prev) => ({ ...prev, event_code: e.target.value }))
              }
              className={inputBaseClass}
            />
          </FormField>

          <FormField id="create-name" label="Name">
            <input
              id="create-name"
              type="text"
              required
              placeholder="Annual Tech Summit"
              value={createForm.name}
              onChange={(e) =>
                setCreateForm((prev) => ({ ...prev, name: e.target.value }))
              }
              className={inputBaseClass}
            />
          </FormField>

          <FormField id="create-venue" label="Venue">
            <input
              id="create-venue"
              type="text"
              required
              placeholder="Grand Convention Hall"
              value={createForm.venue}
              onChange={(e) =>
                setCreateForm((prev) => ({ ...prev, venue: e.target.value }))
              }
              className={inputBaseClass}
            />
          </FormField>

          <FormField id="create-category" label="Category">
            <input
              id="create-category"
              type="text"
              required
              placeholder="Technology"
              value={createForm.category}
              onChange={(e) =>
                setCreateForm((prev) => ({ ...prev, category: e.target.value }))
              }
              className={inputBaseClass}
            />
          </FormField>

          <FormField id="create-date" label="Date & Time">
            <input
              id="create-date"
              type="datetime-local"
              required
              value={createForm.date_time}
              onChange={(e) =>
                setCreateForm((prev) => ({ ...prev, date_time: e.target.value }))
              }
              className={inputBaseClass}
            />
          </FormField>

          <FormField id="create-price" label="Ticket Price">
            <input
              id="create-price"
              type="number"
              min="0"
              step="0.01"
              required
              placeholder="49.99"
              value={createForm.ticket_price}
              onChange={(e) =>
                setCreateForm((prev) => ({ ...prev, ticket_price: e.target.value }))
              }
              className={inputBaseClass}
            />
          </FormField>

          <FormField id="create-seats" label="Seats Available">
            <input
              id="create-seats"
              type="number"
              min="0"
              step="1"
              required
              placeholder="100"
              value={createForm.seats_available}
              onChange={(e) =>
                setCreateForm((prev) => ({ ...prev, seats_available: e.target.value }))
              }
              className={inputBaseClass}
            />
          </FormField>

          <div className="flex items-end">
            <Button type="submit" disabled={creating} className="w-full">
              <PlusCircle className="h-4 w-4" aria-hidden="true" />
              <span>{creating ? 'Creating...' : 'Create Event'}</span>
            </Button>
          </div>
        </form>
      </Card>

      {editingId && (
        <section className="rounded-xl border border-indigo-200 bg-indigo-50/40 p-6 shadow-xs">
          <div className="flex items-center justify-between border-b border-indigo-100 pb-4">
            <h2 className="text-lg font-semibold tracking-tight text-slate-900">Edit Event</h2>
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={() => setEditingId(null)}
            >
              <X className="h-4 w-4" aria-hidden="true" />
              <span>Cancel Edit</span>
            </Button>
          </div>

          <form
            onSubmit={handleEditSubmit}
            className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4"
          >
            <FormField id="edit-code" label="Edit Code">
              <input
                id="edit-code"
                type="text"
                required
                value={editForm.event_code}
                onChange={(e) =>
                  setEditForm((prev) => ({ ...prev, event_code: e.target.value }))
                }
                className={inputBaseClass}
              />
            </FormField>

            <FormField id="edit-name" label="Edit Name">
              <input
                id="edit-name"
                type="text"
                required
                value={editForm.name}
                onChange={(e) =>
                  setEditForm((prev) => ({ ...prev, name: e.target.value }))
                }
                className={inputBaseClass}
              />
            </FormField>

            <FormField id="edit-venue" label="Edit Venue">
              <input
                id="edit-venue"
                type="text"
                required
                value={editForm.venue}
                onChange={(e) =>
                  setEditForm((prev) => ({ ...prev, venue: e.target.value }))
                }
                className={inputBaseClass}
              />
            </FormField>

            <FormField id="edit-category" label="Edit Category">
              <input
                id="edit-category"
                type="text"
                required
                value={editForm.category}
                onChange={(e) =>
                  setEditForm((prev) => ({ ...prev, category: e.target.value }))
                }
                className={inputBaseClass}
              />
            </FormField>

            <FormField id="edit-date" label="Edit Date & Time">
              <input
                id="edit-date"
                type="datetime-local"
                required
                value={editForm.date_time}
                onChange={(e) =>
                  setEditForm((prev) => ({ ...prev, date_time: e.target.value }))
                }
                className={inputBaseClass}
              />
            </FormField>

            <FormField id="edit-price" label="Edit Price">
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
                className={inputBaseClass}
              />
            </FormField>

            <FormField id="edit-seats" label="Edit Seats">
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
                className={inputBaseClass}
              />
            </FormField>

            <div className="flex items-end">
              <Button type="submit" disabled={savingEdit} className="w-full">
                <span>{savingEdit ? 'Saving...' : 'Save Changes'}</span>
              </Button>
            </div>
          </form>
        </section>
      )}

      <section className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold tracking-tight text-slate-900">Manage Events</h2>
        </div>

        {loading ? (
          <Card className="p-12 text-center text-sm text-slate-500">Loading events...</Card>
        ) : events.length === 0 ? (
          <EmptyState
            icon={Calendar}
            title="No events available."
            description="Use the form above to create your first event."
          />
        ) : (
          <div className="space-y-3">
            {events.map((evt) => (
              <article
                key={evt.id}
                data-testid={`admin-event-${evt.id}`}
                className="flex flex-col justify-between gap-4 rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs lg:flex-row lg:items-center"
              >
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge variant="slate" className="font-mono text-[11px]">
                      {evt.event_code}
                    </Badge>
                    <h3 className="text-base font-semibold text-slate-900">{evt.name}</h3>
                    <Badge variant="indigo">{evt.category}</Badge>
                  </div>

                  <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-slate-600">
                    <span className="inline-flex items-center gap-1.5">
                      <MapPin className="h-3.5 w-3.5 text-slate-400" aria-hidden="true" />
                      {evt.venue}
                    </span>
                    <span className="font-medium text-slate-900">
                      ${Number(evt.ticket_price).toFixed(2)}
                    </span>
                    <span className="inline-flex items-center gap-1.5 font-medium text-slate-700">
                      <Users className="h-3.5 w-3.5 text-slate-400" aria-hidden="true" />
                      {evt.seats_available} seats
                    </span>
                  </div>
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
                    className="w-20 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-center text-sm font-medium text-slate-900 focus:border-indigo-600 focus:outline-none focus:ring-2 focus:ring-indigo-600/15"
                  />
                  <Button
                    type="button"
                    variant="softIndigo"
                    size="sm"
                    disabled={addingSeatsId === evt.id}
                    onClick={() => handleAddSeats(evt.id)}
                    className="py-2"
                  >
                    <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                    <span>{addingSeatsId === evt.id ? 'Adding...' : 'Add Seats'}</span>
                  </Button>

                  <Button
                    type="button"
                    variant="secondary"
                    size="sm"
                    onClick={() => startEdit(evt)}
                    className="py-2"
                  >
                    <Pencil className="h-3.5 w-3.5 text-slate-500" aria-hidden="true" />
                    <span>Edit</span>
                  </Button>

                  {confirmDeleteId === evt.id ? (
                    <>
                      <Button
                        type="button"
                        variant="danger"
                        size="sm"
                        disabled={deletingId === evt.id}
                        onClick={() => handleConfirmDelete(evt.id)}
                        className="py-2"
                      >
                        {deletingId === evt.id ? 'Deleting...' : 'Confirm Delete'}
                      </Button>
                      <Button
                        type="button"
                        variant="secondary"
                        size="sm"
                        onClick={() => setConfirmDeleteId(null)}
                        className="py-2"
                      >
                        Cancel
                      </Button>
                    </>
                  ) : (
                    <Button
                      type="button"
                      variant="softRose"
                      size="sm"
                      onClick={() => setConfirmDeleteId(evt.id)}
                      className="py-2"
                    >
                      <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>Delete</span>
                    </Button>
                  )}
                </div>
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
