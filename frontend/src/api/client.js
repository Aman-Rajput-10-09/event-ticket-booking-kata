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
  const data = isJson ? await response.json().catch(() => null) : null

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
