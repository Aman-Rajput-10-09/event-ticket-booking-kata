import { act, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { apiRequest, TOKEN_STORAGE_KEY } from '../api/client'
import { AuthProvider, useAuth } from '../context/AuthContext'

function createJwt(payload) {
  const header = btoa(JSON.stringify({ alg: 'HS256', typ: 'JWT' }))
  const body = btoa(JSON.stringify(payload))
    .replace(/\+/g, '-')
    .replace(/\//g, '_')
    .replace(/=+$/, '')
  return `${header}.${body}.signature`
}

function SessionProbe() {
  const { isAuthenticated, user, token } = useAuth()
  return (
    <div>
      <span data-testid="auth-status">{isAuthenticated ? 'yes' : 'no'}</span>
      <span data-testid="user-sub">{user?.sub ?? 'none'}</span>
      <span data-testid="user-role">{user?.role ?? 'none'}</span>
      <span data-testid="token-value">{token ?? 'none'}</span>
    </div>
  )
}

describe('AuthContext', () => {
  it('restores a valid non-expired token from localStorage', () => {
    const futureExp = Math.floor(Date.now() / 1000) + 3600
    const token = createJwt({ sub: 'user-123', role: 'user', exp: futureExp })
    localStorage.setItem(TOKEN_STORAGE_KEY, token)

    render(
      <MemoryRouter>
        <AuthProvider>
          <SessionProbe />
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(screen.getByTestId('auth-status')).toHaveTextContent('yes')
    expect(screen.getByTestId('user-sub')).toHaveTextContent('user-123')
    expect(screen.getByTestId('user-role')).toHaveTextContent('user')
  })

  it('clears malformed tokens from localStorage on load', () => {
    localStorage.setItem(TOKEN_STORAGE_KEY, 'not-a-valid-jwt')

    render(
      <MemoryRouter>
        <AuthProvider>
          <SessionProbe />
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(screen.getByTestId('auth-status')).toHaveTextContent('no')
    expect(localStorage.getItem(TOKEN_STORAGE_KEY)).toBeNull()
  })

  it('clears expired tokens from localStorage on load', () => {
    const pastExp = Math.floor(Date.now() / 1000) - 60
    const token = createJwt({ sub: 'user-123', role: 'user', exp: pastExp })
    localStorage.setItem(TOKEN_STORAGE_KEY, token)

    render(
      <MemoryRouter>
        <AuthProvider>
          <SessionProbe />
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(screen.getByTestId('auth-status')).toHaveTextContent('no')
    expect(localStorage.getItem(TOKEN_STORAGE_KEY)).toBeNull()
  })

  it('clears session and redirects to /login when a protected request returns 401', async () => {
    const futureExp = Math.floor(Date.now() / 1000) + 3600
    const token = createJwt({ sub: 'user-123', role: 'user', exp: futureExp })
    localStorage.setItem(TOKEN_STORAGE_KEY, token)

    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ detail: 'Token expired' }), {
        status: 401,
        headers: { 'Content-Type': 'application/json' },
      }),
    )

    render(
      <MemoryRouter initialEntries={['/events']}>
        <AuthProvider>
          <Routes>
            <Route path="/login" element={<div>Login Screen</div>} />
            <Route path="/events" element={<SessionProbe />} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>,
    )

    expect(screen.getByTestId('auth-status')).toHaveTextContent('yes')

    await act(async () => {
      await expect(apiRequest('/api/events')).rejects.toThrow('Token expired')
    })

    await waitFor(() => {
      expect(screen.getByText('Login Screen')).toBeInTheDocument()
    })
    expect(localStorage.getItem(TOKEN_STORAGE_KEY)).toBeNull()
  })
})
