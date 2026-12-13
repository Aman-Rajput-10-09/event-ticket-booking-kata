import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'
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

function renderApp(initialPath) {
  return render(
    <MemoryRouter initialEntries={[initialPath]}>
      <App />
    </MemoryRouter>,
  )
}

describe('Route guards and Navbar', () => {
  it('redirects unauthenticated guests from /events to /login and shows guest links', () => {
    renderApp('/events')

    expect(screen.getByRole('heading', { name: /sign in/i })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /login/i })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /register/i })).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: /admin/i })).not.toBeInTheDocument()
  })

  it('allows regular user on /events but redirects from /admin to /events', () => {
    const exp = Math.floor(Date.now() / 1000) + 3600
    localStorage.setItem(
      TOKEN_STORAGE_KEY,
      createJwt({ sub: 'user-1', role: 'user', exp }),
    )

    renderApp('/admin')

    expect(screen.getByRole('heading', { name: /upcoming events/i })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /events/i })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /my bookings/i })).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: /admin/i })).not.toBeInTheDocument()
  })

  it('allows admin user on /admin and shows Admin navbar link', () => {
    const exp = Math.floor(Date.now() / 1000) + 3600
    localStorage.setItem(
      TOKEN_STORAGE_KEY,
      createJwt({ sub: 'admin-1', role: 'admin', exp }),
    )

    renderApp('/admin')

    expect(screen.getByRole('heading', { name: /admin panel/i })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /admin/i })).toBeInTheDocument()
  })

  it('logs out user and redirects to /login when clicking Logout', async () => {
    const user = userEvent.setup()
    const exp = Math.floor(Date.now() / 1000) + 3600
    localStorage.setItem(
      TOKEN_STORAGE_KEY,
      createJwt({ sub: 'user-1', role: 'user', exp }),
    )

    renderApp('/events')
    await user.click(screen.getByRole('button', { name: /logout/i }))

    expect(screen.getByRole('heading', { name: /sign in/i })).toBeInTheDocument()
    expect(localStorage.getItem(TOKEN_STORAGE_KEY)).toBeNull()
  })
})
