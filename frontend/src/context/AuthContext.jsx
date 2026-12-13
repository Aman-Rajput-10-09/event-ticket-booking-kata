import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { setUnauthorizedHandler, TOKEN_STORAGE_KEY } from '../api/client'

const AuthContext = createContext(null)

export function decodeJwtPayload(token) {
  if (!token || typeof token !== 'string') {
    return null
  }

  const parts = token.split('.')
  if (parts.length !== 3) {
    return null
  }

  try {
    const base64 = parts[1].replace(/-/g, '+').replace(/_/g, '/')
    const padded = base64.padEnd(base64.length + ((4 - (base64.length % 4)) % 4), '=')
    const payload = JSON.parse(atob(padded))

    if (
      !payload ||
      typeof payload.sub !== 'string' ||
      (payload.role !== 'user' && payload.role !== 'admin') ||
      typeof payload.exp !== 'number'
    ) {
      return null
    }

    if (payload.exp * 1000 <= Date.now()) {
      return null
    }

    return {
      sub: payload.sub,
      role: payload.role,
      exp: payload.exp,
    }
  } catch {
    return null
  }
}

function loadInitialSession() {
  const stored = localStorage.getItem(TOKEN_STORAGE_KEY)
  if (!stored) {
    return { token: null, user: null }
  }

  const user = decodeJwtPayload(stored)
  if (!user) {
    localStorage.removeItem(TOKEN_STORAGE_KEY)
    return { token: null, user: null }
  }

  return { token: stored, user }
}

export function AuthProvider({ children }) {
  const navigate = useNavigate()
  const [session, setSession] = useState(loadInitialSession)

  const clearSession = useCallback(() => {
    localStorage.removeItem(TOKEN_STORAGE_KEY)
    setSession({ token: null, user: null })
  }, [])

  const login = useCallback(
    (accessToken) => {
      const user = decodeJwtPayload(accessToken)
      if (!user) {
        clearSession()
        return false
      }
      localStorage.setItem(TOKEN_STORAGE_KEY, accessToken)
      setSession({ token: accessToken, user })
      return true
    },
    [clearSession],
  )

  const logout = useCallback(() => {
    clearSession()
    navigate('/login', { replace: true })
  }, [clearSession, navigate])

  useEffect(() => {
    setUnauthorizedHandler(() => {
      clearSession()
      navigate('/login', { replace: true })
    })
    return () => setUnauthorizedHandler(null)
  }, [clearSession, navigate])

  const value = useMemo(
    () => ({
      token: session.token,
      user: session.user,
      isAuthenticated: Boolean(session.token && session.user),
      isAdmin: session.user?.role === 'admin',
      login,
      logout,
    }),
    [session, login, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return ctx
}
