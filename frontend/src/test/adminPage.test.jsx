import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import App from '../App'
import { TOKEN_STORAGE_KEY } from '../api/client'

function createJwt(payload) {
  const header = btoa(JSON.stringify({ alg: 'HS256', typ: 'JWT' }))
  const body = btoa(JSON.stringify(payload))
    .replace(/\+/g, '-')
    .replace(/\//g, '_')
    .replace(/=+$/, '')
  return `${header}.${body}.signature`
}

function renderAdminPage(role = 'admin') {
  const exp = Math.floor(Date.now() / 1000) + 3600
  localStorage.setItem(
    TOKEN_STORAGE_KEY,
    createJwt({ sub: 'admin-1', role, exp }),
  )
  return render(
    <MemoryRouter initialEntries={['/admin']}>
      <App />
    </MemoryRouter>,
  )
}

const futureDate = '2026-12-25T18:00:00Z'

describe('AdminPage', () => {
  it('blocks non-admin users from /admin and redirects to /events', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(JSON.stringify([]), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    )

    renderAdminPage('user')

    expect(await screen.findByRole('heading', { name: /upcoming events/i })).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: /admin panel/i })).not.toBeInTheDocument()
  })

  it('creates an event, updates with full payload, adds seats, and handles 204/409 delete', async () => {
    const user = userEvent.setup()
    const baseEvent = {
      id: 'evt-1',
      event_code: 'CONF-01',
      name: 'Tech Conf',
      venue: 'Hall A',
      category: 'Tech',
      date_time: futureDate,
      ticket_price: '99.00',
      seats_available: 50,
      created_at: futureDate,
    }

    const fetchSpy = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(
        new Response(JSON.stringify([baseEvent]), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        }),
      )
      // Create event
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            ...baseEvent,
            id: 'evt-2',
            event_code: 'NEW-02',
            name: 'New Gala',
          }),
          { status: 201, headers: { 'Content-Type': 'application/json' } },
        ),
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify([
            baseEvent,
            { ...baseEvent, id: 'evt-2', event_code: 'NEW-02', name: 'New Gala' },
          ]),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        ),
      )
      // Edit event (PUT full payload)
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({ ...baseEvent, name: 'Tech Conf Updated' }),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        ),
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify([{ ...baseEvent, name: 'Tech Conf Updated' }]),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        ),
      )
      // Add seats
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({ ...baseEvent, name: 'Tech Conf Updated', seats_available: 65 }),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        ),
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify([{ ...baseEvent, name: 'Tech Conf Updated', seats_available: 65 }]),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        ),
      )
      // Delete conflict 409
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({ detail: 'Cannot delete event with existing bookings.' }),
          { status: 409, headers: { 'Content-Type': 'application/json' } },
        ),
      )
      // Delete success 204 empty body
      .mockResolvedValueOnce(new Response(null, { status: 204 }))
      .mockResolvedValueOnce(
        new Response(JSON.stringify([]), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        }),
      )

    renderAdminPage('admin')

    await screen.findByText('Tech Conf')

    // 1. Create event
    await user.type(screen.getByLabelText(/event code/i), 'NEW-02')
    await user.type(screen.getByLabelText(/^name$/i), 'New Gala')
    await user.type(screen.getByLabelText(/venue/i), 'Grand Hall')
    await user.type(screen.getByLabelText(/category/i), 'Gala')
    await user.type(screen.getByLabelText(/date & time/i), '2026-12-28T19:00')
    await user.type(screen.getByLabelText(/ticket price/i), '120')
    await user.type(screen.getByLabelText(/seats available/i), '40')
    await user.click(screen.getByRole('button', { name: /create event/i }))

    expect(await screen.findByText('New Gala')).toBeInTheDocument()
    const createBody = JSON.parse(fetchSpy.mock.calls[1][1].body)
    expect(createBody).toMatchObject({
      event_code: 'NEW-02',
      name: 'New Gala',
      venue: 'Grand Hall',
      category: 'Gala',
      ticket_price: 120,
      seats_available: 40,
    })
    expect(createBody.date_time).toMatch(/Z$/)

    // 2. Edit event with full payload
    const row = screen.getByTestId('admin-event-evt-1')
    await user.click(within(row).getByRole('button', { name: /edit/i }))
    const editNameInput = screen.getByLabelText(/edit name/i)
    await user.clear(editNameInput)
    await user.type(editNameInput, 'Tech Conf Updated')
    await user.click(screen.getByRole('button', { name: /save changes/i }))

    expect(await screen.findByText('Tech Conf Updated')).toBeInTheDocument()
    const putBody = JSON.parse(fetchSpy.mock.calls[3][1].body)
    expect(putBody).toMatchObject({
      event_code: 'CONF-01',
      name: 'Tech Conf Updated',
      venue: 'Hall A',
      category: 'Tech',
      ticket_price: 99,
      seats_available: 50,
    })

    // 3. Add seats
    const updatedRow = screen.getByTestId('admin-event-evt-1')
    const seatsInput = within(updatedRow).getByLabelText(/add seats/i)
    await user.clear(seatsInput)
    await user.type(seatsInput, '15')
    await user.click(within(updatedRow).getByRole('button', { name: /add seats/i }))

    expect(await screen.findByText(/65 seats/i)).toBeInTheDocument()
    expect(JSON.parse(fetchSpy.mock.calls[5][1].body)).toEqual({ seats: 15 })

    // 4. Delete 409 conflict then 204 success
    await user.click(within(updatedRow).getByRole('button', { name: /^delete$/i }))
    await user.click(within(updatedRow).getByRole('button', { name: /confirm delete/i }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Cannot delete event with existing bookings.',
    )

    await user.click(within(updatedRow).getByRole('button', { name: /^delete$/i }))
    await user.click(within(updatedRow).getByRole('button', { name: /confirm delete/i }))

    await waitFor(() => {
      expect(screen.queryByTestId('admin-event-evt-1')).not.toBeInTheDocument()
    })
  })
})
