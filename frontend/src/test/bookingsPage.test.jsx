import { render, screen, within } from '@testing-library/react'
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

function renderBookingsPage() {
  const exp = Math.floor(Date.now() / 1000) + 3600
  localStorage.setItem(
    TOKEN_STORAGE_KEY,
    createJwt({ sub: 'user-1', role: 'user', exp }),
  )
  return render(
    <MemoryRouter initialEntries={['/bookings']}>
      <App />
    </MemoryRouter>,
  )
}

const futureDate = new Date(Date.now() + 7 * 24 * 3600 * 1000).toISOString()
const pastDate = new Date(Date.now() - 24 * 3600 * 1000).toISOString()

describe('MyBookingsPage', () => {
  it('matches bookings to events, enforces cancellation eligibility, and updates status', async () => {
    const user = userEvent.setup()
    const fetchSpy = vi
      .spyOn(globalThis, 'fetch')
      .mockImplementation((url) => {
        if (url.endsWith('/api/bookings/me')) {
          return Promise.resolve(
            new Response(
              JSON.stringify([
                {
                  id: 'bkg-future',
                  user_id: 'user-1',
                  event_id: 'evt-future',
                  tickets: 2,
                  total_price: '99.00',
                  booked_at: '2026-12-13T12:00:00Z',
                  status: 'confirmed',
                },
                {
                  id: 'bkg-past',
                  user_id: 'user-1',
                  event_id: 'evt-past',
                  tickets: 1,
                  total_price: '25.00',
                  booked_at: '2026-12-10T12:00:00Z',
                  status: 'confirmed',
                },
                {
                  id: 'bkg-cancelled',
                  user_id: 'user-1',
                  event_id: 'evt-future',
                  tickets: 1,
                  total_price: '49.50',
                  booked_at: '2026-12-12T12:00:00Z',
                  status: 'cancelled',
                },
              ]),
              { status: 200, headers: { 'Content-Type': 'application/json' } },
            ),
          )
        }

        if (url.endsWith('/api/events/search')) {
          return Promise.resolve(
            new Response(
              JSON.stringify([
                {
                  id: 'evt-future',
                  event_code: 'FUT-01',
                  name: 'Future Concert',
                  venue: 'Main Hall',
                  category: 'Music',
                  date_time: futureDate,
                  ticket_price: '49.50',
                  seats_available: 20,
                  created_at: futureDate,
                },
                {
                  id: 'evt-past',
                  event_code: 'PST-01',
                  name: 'Past Meetup',
                  venue: 'Old Room',
                  category: 'Tech',
                  date_time: pastDate,
                  ticket_price: '25.00',
                  seats_available: 10,
                  created_at: pastDate,
                },
              ]),
              { status: 200, headers: { 'Content-Type': 'application/json' } },
            ),
          )
        }

        if (url.endsWith('/api/bookings/bkg-future/cancel')) {
          return Promise.resolve(
            new Response(
              JSON.stringify({
                id: 'bkg-future',
                user_id: 'user-1',
                event_id: 'evt-future',
                tickets: 2,
                total_price: '99.00',
                booked_at: '2026-12-13T12:00:00Z',
                status: 'cancelled',
              }),
              { status: 200, headers: { 'Content-Type': 'application/json' } },
            ),
          )
        }

        return Promise.reject(new Error(`Unexpected fetch: ${url}`))
      })

    renderBookingsPage()

    const futureCard = await screen.findByTestId('booking-card-bkg-future')
    expect(within(futureCard).getByText('Future Concert')).toBeInTheDocument()
    expect(within(futureCard).getByText(/\$99\.00/)).toBeInTheDocument()
    expect(within(futureCard).getByText(/2 tickets/i)).toBeInTheDocument()
    expect(within(futureCard).getByText('confirmed')).toBeInTheDocument()
    const cancelBtn = within(futureCard).getByRole('button', { name: /cancel booking/i })

    const pastCard = screen.getByTestId('booking-card-bkg-past')
    expect(within(pastCard).getByText('Past Meetup')).toBeInTheDocument()
    expect(within(pastCard).queryByRole('button', { name: /cancel booking/i })).not.toBeInTheDocument()

    const cancelledCard = screen.getByTestId('booking-card-bkg-cancelled')
    expect(within(cancelledCard).queryByRole('button', { name: /cancel booking/i })).not.toBeInTheDocument()

    await user.click(cancelBtn)

    expect(await screen.findByRole('status')).toHaveTextContent(/booking cancelled/i)
    expect(within(futureCard).getByText('cancelled')).toBeInTheDocument()
    expect(within(futureCard).queryByRole('button', { name: /cancel booking/i })).not.toBeInTheDocument()
    expect(fetchSpy).toHaveBeenCalledWith(
      expect.stringMatching(/\/api\/bookings\/bkg-future\/cancel$/),
      expect.objectContaining({ method: 'POST' }),
    )
  })
})
