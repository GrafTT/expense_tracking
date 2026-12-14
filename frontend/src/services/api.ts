import type { UserRead } from '../types.ts'

export interface TokenPair {
  access_token: string
  refresh_token: string
  access_expires_at: string
  refresh_expires_at: string
}

export interface LoginRequest {
  username: string
  password: string
}

export interface RegisterRequest {
  first_name: string
  last_name: string
  username: string
  password: string
}

const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000/api/v1'

// Store tokens in localStorage
export const saveTokens = (tokens: TokenPair) => {
  localStorage.setItem('access_token', tokens.access_token)
  localStorage.setItem('refresh_token', tokens.refresh_token)
  localStorage.setItem('access_expires_at', tokens.access_expires_at)
  localStorage.setItem('refresh_expires_at', tokens.refresh_expires_at)
}

export const getAccessToken = (): string | null => {
  return localStorage.getItem('access_token')
}

export const getRefreshToken = (): string | null => {
  return localStorage.getItem('refresh_token')
}

export const clearTokens = () => {
  localStorage.removeItem('access_token')
  localStorage.removeItem('refresh_token')
  localStorage.removeItem('access_expires_at')
  localStorage.removeItem('refresh_expires_at')
}

export const refreshToken = async (): Promise<string | null> => {
  const refresh = getRefreshToken()
  if (!refresh) return null

  try {
    const res = await fetch(`${API_URL}/auth/refresh`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ refresh_token: refresh }),
    })

    if (!res.ok) {
      clearTokens()
      return null
    }

    const data = await res.json()
    saveTokens({ access_token: data.access_token, refresh_token: refresh, access_expires_at: data.access_expires_at, refresh_expires_at: '' })
    return data.access_token
  } catch {
    clearTokens()
    return null
  }
}

export const register = async (data: RegisterRequest): Promise<UserRead> => {
  const res = await fetch(`${API_URL}/auth/register`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  })

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}))
    throw new Error(errorData.detail || `Registration failed: ${res.statusText}`)
  }

  return res.json()
}

export const login = async (data: LoginRequest): Promise<TokenPair> => {
  const res = await fetch(`${API_URL}/auth/login`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  })

  if (!res.ok) {
    throw new Error('Login failed')
  }

  return res.json()
}

export const getCurrentUser = async (): Promise<UserRead> => {
  const token = getAccessToken()
  if (!token) throw new Error('No access token')

  const res = await fetch(`${API_URL}/users/my_profile`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  })

  if (!res.ok) {
    throw new Error('Failed to fetch user profile')
  }

  return res.json()
}
