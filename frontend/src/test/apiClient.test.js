import { describe, expect, it, vi } from 'vitest'
import { apiRequest, setUnauthorizedHandler, TOKEN_STORAGE_KEY } from '../api/client'

describe('apiRequest', () => {
  it('attaches Authorization Bearer header for protected requests when token exists', async () => {
    localStorage.setItem(TOKEN_STORAGE_KEY, 'test-jwt-token')
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ ok: true }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    )

    const data = await apiRequest('/api/events')

    expect(data).toEqual({ ok: true })
    expect(fetchSpy).toHaveBeenCalledTimes(1)
    const [url, options] = fetchSpy.mock.calls[0]
    expect(url).toMatch(/\/api\/events$/)
    expect(options.headers.Authorization).toBe('Bearer test-jwt-token')
  })

  it('calls unauthorized handler on 401 for protected requests', async () => {
    localStorage.setItem(TOKEN_STORAGE_KEY, 'expired-or-revoked-token')
    const onUnauthorized = vi.fn()
    setUnauthorizedHandler(onUnauthorized)

    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ detail: 'Could not validate credentials.' }), {
        status: 401,
        headers: { 'Content-Type': 'application/json' },
      }),
    )

    await expect(apiRequest('/api/bookings/me')).rejects.toThrow(
      'Could not validate credentials.',
    )
    expect(onUnauthorized).toHaveBeenCalledTimes(1)
  })

  it('does not call unauthorized handler on 401 when auth is false (login)', async () => {
    const onUnauthorized = vi.fn()
    setUnauthorizedHandler(onUnauthorized)

    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ detail: 'Invalid email or password.' }), {
        status: 401,
        headers: { 'Content-Type': 'application/json' },
      }),
    )

    await expect(
      apiRequest('/api/auth/login', {
        method: 'POST',
        body: { email: 'user@example.com', password: 'wrong' },
        auth: false,
      }),
    ).rejects.toThrow('Invalid email or password.')
    expect(onUnauthorized).not.toHaveBeenCalled()
  })

  it('formats FastAPI 422 validation error arrays cleanly', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(
        JSON.stringify({
          detail: [
            {
              loc: ['body', 'password'],
              msg: 'String should have at least 8 characters',
            },
          ],
        }),
        {
          status: 422,
          headers: { 'Content-Type': 'application/json' },
        },
      ),
    )

    await expect(
      apiRequest('/api/auth/register', {
        method: 'POST',
        body: { email: 'a@b.com', full_name: 'A', password: '123' },
        auth: false,
      }),
    ).rejects.toThrow('password: String should have at least 8 characters')
  })
})
