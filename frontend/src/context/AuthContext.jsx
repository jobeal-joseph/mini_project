import { createContext, useContext, useState, useCallback, useEffect } from 'react'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const u = localStorage.getItem('hotel_user')
      return u ? JSON.parse(u) : null
    } catch {
      return null
    }
  })
  const [token, setToken] = useState(() => localStorage.getItem('hotel_token'))
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (token) {
      localStorage.setItem('hotel_token', token)
    } else {
      localStorage.removeItem('hotel_token')
      localStorage.removeItem('hotel_user')
      setUser(null)
    }
    setLoading(false)
  }, [token])

  const login = useCallback(async (email, password) => {
    const r = await fetch(`${API_URL}/api/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password }),
    })
    const data = await r.json().catch(() => ({}))
    if (!r.ok) throw new Error(data.error || 'Login failed')
    setToken(data.token)
    const u = data.user
    setUser(u)
    if (u) localStorage.setItem('hotel_user', JSON.stringify(u))
    return data
  }, [])

  const signup = useCallback(async (email, password, name) => {
    const r = await fetch(`${API_URL}/api/auth/signup`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password, name }),
    })
    const data = await r.json().catch(() => ({}))
    if (!r.ok) throw new Error(data.error || 'Signup failed')
    setToken(data.token)
    const u = data.user
    setUser(u)
    if (u) localStorage.setItem('hotel_user', JSON.stringify(u))
    return data
  }, [])

  const logout = useCallback(() => {
    setToken(null)
    setUser(null)
  }, [])

  const getLiveKitToken = useCallback(async (room = 'hotel-voice') => {
    if (!token) throw new Error('Not logged in')
    const r = await fetch(
      `${API_URL}/api/token?room=${encodeURIComponent(room)}`,
      { headers: { Authorization: `Bearer ${token}` } }
    )
    const data = await r.json().catch(() => ({}))
    if (r.status === 401) {
      setToken(null)
      setUser(null)
      localStorage.removeItem('hotel_token')
      localStorage.removeItem('hotel_user')
      throw new Error('Session expired, please log in again')
    }
    if (!r.ok) throw new Error(data.error || 'Failed to get token')
    return data
  }, [token])

  const value = {
    user,
    token,
    loading,
    login,
    signup,
    logout,
    getLiveKitToken,
    isAuthenticated: !!token,
    API_URL,
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
