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

function setLoggedInUser(role = 'user') {
  const exp = Math.floor(Date.now() / 1000) + 3600
  localStorage.setItem(
    TOKEN_STORAGE_KEY,
    createJwt({ sub: 'user-1', role, exp }),
  )
}

function renderEventsPage() {
  setLoggedInUser('user')
  return render(
    <MemoryRouter initialEntries={['/events']}>
      <App />
    </MemoryRouter>,
  )
}

const futureDate = new Date(Date.now() + 7 * 24 * 3600 * 1000).toISOString()
const pastDate = new Date(Date.now() - 24 * 3600 * 1000).toISOString()

describe('EventsPage', () => {
  it('loads upcoming events and disables booking for sold-out or started events', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(
        JSON.stringify([
          {
            id: 'evt-1',
            event_code: 'ROCK-01',
            name: 'Rock Concert',
            venue: 'Main Arena',
            category: 'Music',
            date_time: futureDate,
            ticket_price: '49.50',
            seats_available: 10,
            created_at: futureDate,
          },
          {
            id: 'evt-2',
            event_code: 'JAZZ-02',
            name: 'Sold Out Jazz',
            venue: 'Blue Hall',
            category: 'Music',
            date_time: futureDate,
            ticket_price: '30.00',
            seats_available: 0,
            created_at: futureDate,
          },
          {
            id: 'evt-3',
            event_code: 'PAST-03',
            name: 'Started Expo',
            venue: 'Expo Center',
            category: 'Tech',
            date_time: pastDate,
            ticket_price: '15.00',
            seats_available: 5,
            created_at: pastDate,
          },
        ]),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      ),
    )

    renderEventsPage()

    expect(await screen.findByText('Rock Concert')).toBeInTheDocument()
    expect(screen.getByText('ROCK-01')).toBeInTheDocument()
    expect(screen.getByText('Main Arena')).toBeInTheDocument()

    const rockCard = screen.getByTestId('event-card-evt-1')
    expect(within(rockCard).getByRole('button', { name: /book/i })).toBeEnabled()

    const soldOutCard = screen.getByTestId('event-card-evt-2')
    expect(within(soldOutCard).getByRole('button', { name: /sold out/i })).toBeDisabled()

    const pastCard = screen.getByTestId('event-card-evt-3')
    expect(within(pastCard).getByRole('button', { name: /event started/i })).toBeDisabled()
  })

  it('serializes search filters with timezone-aware dates and resets back to upcoming events', async () => {
    const user = userEvent.setup()
    const fetchSpy = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(
        new Response(JSON.stringify([]), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        }),
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify([
            {
              id: 'evt-1',
              event_code: 'ROCK-01',
              name: 'Rock Concert',
              venue: 'Main Arena',
              category: 'Music',
              date_time: futureDate,
              ticket_price: '49.50',
              seats_available: 10,
              created_at: futureDate,
            },
          ]),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        ),
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify([]), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        }),
      )

    renderEventsPage()
    await screen.findByText(/no upcoming events found/i)

    await user.type(screen.getByLabelText(/event name/i), 'Rock')
    await user.type(screen.getByLabelText(/venue/i), 'Arena')
    await user.type(screen.getByLabelText(/category/i), 'Music')
    await user.type(screen.getByLabelText(/from date/i), '2026-12-20T10:00')
    await user.type(screen.getByLabelText(/to date/i), '2026-12-25T22:00')
    await user.type(screen.getByLabelText(/min price/i), '20')
    await user.type(screen.getByLabelText(/max price/i), '80')

    await user.click(screen.getByRole('button', { name: /search/i }))

    expect(await screen.findByText('Rock Concert')).toBeInTheDocument()

    const searchUrl = fetchSpy.mock.calls[1][0]
    const parsed = new URL(searchUrl)
    expect(parsed.pathname).toBe('/api/events/search')
    expect(parsed.searchParams.get('name')).toBe('Rock')
    expect(parsed.searchParams.get('venue')).toBe('Arena')
    expect(parsed.searchParams.get('category')).toBe('Music')
    expect(parsed.searchParams.get('date_from')).toMatch(/Z$/)
    expect(parsed.searchParams.get('date_to')).toMatch(/Z$/)
    expect(parsed.searchParams.get('min_price')).toBe('20')
    expect(parsed.searchParams.get('max_price')).toBe('80')

    await user.click(screen.getByRole('button', { name: /clear/i }))

    await waitFor(() => {
      expect(fetchSpy).toHaveBeenCalledTimes(3)
    })
    expect(new URL(fetchSpy.mock.calls[2][0]).pathname).toBe('/api/events')
    expect(screen.getByLabelText(/event name/i)).toHaveValue('')
  })

  it('books tickets, refreshes seat availability, and surfaces 409 seat conflicts', async () => {
    const user = userEvent.setup()
    const fetchSpy = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify([
            {
              id: 'evt-1',
              event_code: 'ROCK-01',
              name: 'Rock Concert',
              venue: 'Main Arena',
              category: 'Music',
              date_time: futureDate,
              ticket_price: '50.00',
              seats_available: 5,
              created_at: futureDate,
            },
          ]),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        ),
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            id: 'bkg-1',
            user_id: 'user-1',
            event_id: 'evt-1',
            tickets: 2,
            total_price: '100.00',
            booked_at: futureDate,
            status: 'confirmed',
          }),
          { status: 201, headers: { 'Content-Type': 'application/json' } },
        ),
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify([
            {
              id: 'evt-1',
              event_code: 'ROCK-01',
              name: 'Rock Concert',
              venue: 'Main Arena',
              category: 'Music',
              date_time: futureDate,
              ticket_price: '50.00',
              seats_available: 3,
              created_at: futureDate,
            },
          ]),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        ),
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ detail: 'Not enough seats available.' }), {
          status: 409,
          headers: { 'Content-Type': 'application/json' },
        }),
      )

    renderEventsPage()

    const card = await screen.findByTestId('event-card-evt-1')
    const ticketInput = within(card).getByLabelText(/tickets/i)
    await user.clear(ticketInput)
    await user.type(ticketInput, '2')
    await user.click(within(card).getByRole('button', { name: /book/i }))

    expect(await screen.findByRole('status')).toHaveTextContent(/booked 2 ticket/i)
    expect(JSON.parse(fetchSpy.mock.calls[1][1].body)).toEqual({ tickets: 2 })
    expect(await screen.findByText(/3 seats left/i)).toBeInTheDocument()

    await user.clear(ticketInput)
    await user.type(ticketInput, '4')
    await user.click(within(card).getByRole('button', { name: /book/i }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Not enough seats available.',
    )
  })
})
