export const TOKEN_STORAGE_KEY = 'access_token'

const DEFAULT_API_BASE_URL = 'http://localhost:8000'

let unauthorizedHandler = null

export function getApiBaseUrl() {
  const configured = import.meta.env.VITE_API_BASE_URL || DEFAULT_API_BASE_URL
  return configured.replace(/\/+$/, '')
}

export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = handler
}

export class ApiError extends Error {
  constructor(message, status, details = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.details = details
  }
}

export function formatApiError(data, fallbackMessage = 'Request failed.') {
  if (!data || typeof data !== 'object') {
    return fallbackMessage
  }

  if (typeof data.detail === 'string' && data.detail.trim()) {
    return data.detail
  }

  if (Array.isArray(data.detail) && data.detail.length > 0) {
    return data.detail
      .map((item) => {
        if (!item || typeof item !== 'object') {
          return String(item)
        }
        const field = Array.isArray(item.loc)
          ? item.loc[item.loc.length - 1]
          : null
        const msg = item.msg || 'Invalid value'
        return field && field !== 'body' ? `${field}: ${msg}` : msg
      })
      .join('; ')
  }

  return fallbackMessage
}

export async function apiRequest(path, options = {}) {
  const {
    method = 'GET',
    body,
    headers = {},
    auth = true,
  } = options

  const requestHeaders = { ...headers }

  if (auth) {
    const token = localStorage.getItem(TOKEN_STORAGE_KEY)
    if (token) {
      requestHeaders.Authorization = `Bearer ${token}`
    }
  }

  let requestBody = body
  if (body !== undefined && !(body instanceof FormData)) {
    requestHeaders['Content-Type'] =
      requestHeaders['Content-Type'] || 'application/json'
    if (typeof body !== 'string') {
      requestBody = JSON.stringify(body)
    }
  }

  const response = await fetch(`${getApiBaseUrl()}${path}`, {
    method,
    headers: requestHeaders,
    body: requestBody,
  })

  const contentType = response.headers.get('content-type') || ''
  const isJson = contentType.includes('application/json')
  const data =
    response.status === 204 || !isJson
      ? null
      : await response.json().catch(() => null)

  if (!response.ok) {
    if (response.status === 401 && auth && typeof unauthorizedHandler === 'function') {
      unauthorizedHandler()
    }
    const message = formatApiError(
      data,
      `Request failed with status ${response.status}.`,
    )
    throw new ApiError(message, response.status, data?.detail ?? null)
  }

  return data
}

export function registerUser({ email, full_name, password }) {
  return apiRequest('/api/auth/register', {
    method: 'POST',
    body: { email, full_name, password },
    auth: false,
  })
}

export function loginUser({ email, password }) {
  return apiRequest('/api/auth/login', {
    method: 'POST',
    body: { email, password },
    auth: false,
  })
}

export function listUpcomingEvents() {
  return apiRequest('/api/events')
}

export function searchEvents(filters = {}) {
  const params = new URLSearchParams()
  const keys = [
    'name',
    'venue',
    'category',
    'date_from',
    'date_to',
    'min_price',
    'max_price',
  ]
  for (const key of keys) {
    const value = filters[key]
    if (value !== undefined && value !== null && String(value).trim() !== '') {
      params.set(key, String(value).trim())
    }
  }
  const qs = params.toString()
  return apiRequest(qs ? `/api/events/search?${qs}` : '/api/events/search')
}

export function bookTickets(eventId, tickets) {
  return apiRequest(`/api/events/${eventId}/book`, {
    method: 'POST',
    body: { tickets },
  })
}

export function getMyBookings() {
  return apiRequest('/api/bookings/me')
}

export function cancelBooking(bookingId) {
  return apiRequest(`/api/bookings/${bookingId}/cancel`, {
    method: 'POST',
  })
}

export function createEvent(payload) {
  return apiRequest('/api/events', {
    method: 'POST',
    body: payload,
  })
}

export function updateEvent(eventId, payload) {
  return apiRequest(`/api/events/${eventId}`, {
    method: 'PUT',
    body: payload,
  })
}

export function deleteEvent(eventId) {
  return apiRequest(`/api/events/${eventId}`, {
    method: 'DELETE',
  })
}

export function addEventSeats(eventId, seats) {
  return apiRequest(`/api/events/${eventId}/add-seats`, {
    method: 'POST',
    body: { seats },
  })
}
