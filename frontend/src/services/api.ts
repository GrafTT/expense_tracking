import type { UserRead, TransactionType } from '../types.ts'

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

let refreshPromise: Promise<string | null> | null = null

const performRefresh = async (): Promise<string | null> => {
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
    saveTokens({
      access_token: data.access_token,
      refresh_token: data.refresh_token ?? refresh,
      access_expires_at: data.access_expires_at ?? '',
      refresh_expires_at: data.refresh_expires_at ?? '',
    })
    return data.access_token
  } catch {
    clearTokens()
    return null
  }
}

export const refreshToken = (): Promise<string | null> => {
  if (!refreshPromise) {
    refreshPromise = performRefresh().finally(() => {
      refreshPromise = null
    })
  }
  return refreshPromise
}

const PUBLIC_AUTH_PATHS = new Set(['/auth/login', '/auth/register', '/auth/refresh'])

const apiFetch = async (path: string, init: RequestInit = {}): Promise<Response> => {
  const headers = new Headers(init.headers)
  const token = getAccessToken()
  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }

  let res = await fetch(`${API_URL}${path}`, { ...init, headers })

  if (res.status === 401 && !PUBLIC_AUTH_PATHS.has(path.split('?')[0])) {
    const newToken = await refreshToken()
    if (newToken) {
      headers.set('Authorization', `Bearer ${newToken}`)
      res = await fetch(`${API_URL}${path}`, { ...init, headers })
    }
    if (res.status === 401) {
      clearTokens()
      window.dispatchEvent(new Event('auth-401'))
    }
  }

  return res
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

export const login = async (data: LoginRequest): Promise<{ access_token: string, refresh_token: string, user: UserRead }> => {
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

  const dataWithUser = await res.json()
  const { access_token, refresh_token, user } = dataWithUser
  saveTokens({
    access_token,
    refresh_token,
    access_expires_at: dataWithUser.access_expires_at ?? '',
    refresh_expires_at: dataWithUser.refresh_expires_at ?? '',
  })
  localStorage.setItem('user', JSON.stringify(user))
  return { access_token, refresh_token, user }
}

export const getCurrentUser = async (): Promise<UserRead> => {
  const res = await apiFetch('/users/my_profile')

  if (!res.ok) {
    throw new Error('Failed to fetch user profile')
  }

  return res.json()
}

export const getUser = (): UserRead | null => {
  try {
    const userStr = localStorage.getItem('user')
    if (!userStr) return null
    return JSON.parse(userStr) as UserRead
  } catch {
    return null
  }
}

// Categories
export interface CategoryCreate {
  name: string
  type: TransactionType
}

export interface CategoryRead {
  id: number
  name: string
  type: TransactionType
  user_id: number
  is_system: boolean
  created_at: string
}

export const getCategories = async (type?: TransactionType): Promise<CategoryRead[]> => {
  const path = type ? `/categories?type=${type}` : '/categories'
  const res = await apiFetch(path)

  if (!res.ok) {
    throw new Error('Failed to fetch categories')
  }

  const data = await res.json()
  // API returns PaginatedResponse with items array
  return data.items || data
}

export const createCategory = async (data: CategoryCreate): Promise<CategoryRead> => {
  const res = await apiFetch('/categories', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  })

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}))
    throw new Error(errorData.detail || 'Failed to create category')
  }

  return res.json()
}

export const updateCategory = async (id: number, data: Partial<CategoryCreate>): Promise<CategoryRead> => {
  const res = await apiFetch(`/categories/${id}`, {
    method: 'PATCH',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  })

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}))
    throw new Error(errorData.detail || 'Failed to update category')
  }

  return res.json()
}

export const deleteCategory = async (id: number): Promise<void> => {
  const res = await apiFetch(`/categories/${id}`, {
    method: 'DELETE',
  })

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}))
    throw new Error(errorData.detail || 'Failed to delete category')
  }
}

// Groups
export interface GroupCreate {
  name: string
}

export interface GroupRead {
  id: number
  name: string
  owner_id: number
  created_at: string
}

export const getGroups = async (): Promise<GroupRead[]> => {
  const res = await apiFetch('/groups')

  if (!res.ok) {
    throw new Error('Failed to fetch groups')
  }

  const data = await res.json()
  // API returns PaginatedResponse with items array
  return data.items || data
}

export const createGroup = async (data: GroupCreate): Promise<GroupRead> => {
  const res = await apiFetch('/groups', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  })

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}))
    throw new Error(errorData.detail || 'Failed to create group')
  }

  return res.json()
}

export const updateGroup = async (id: number, data: GroupCreate): Promise<GroupRead> => {
  const res = await apiFetch(`/groups/${id}`, {
    method: 'PATCH',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  })

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}))
    throw new Error(errorData.detail || 'Failed to update group')
  }

  return res.json()
}

export const deleteGroup = async (id: number): Promise<void> => {
  const res = await apiFetch(`/groups/${id}`, {
    method: 'DELETE',
  })

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}))
    throw new Error(errorData.detail || 'Failed to delete group')
  }
}

// Transactions
export interface TransactionCreate {
  title: string
  description?: string
  type: TransactionType
  amount: number
  transaction_date: string
  category_id: number
  group_id?: number | null
}

export interface TransactionRead {
  id: number
  title: string
  description?: string
  type: TransactionType
  amount: number
  transaction_date: string
  category_id: number
  group_id?: number | null
  created_at: string
}

export interface TransactionQueryParams {
  type?: TransactionType
  category_id?: number
  date_from?: string
  date_to?: string
  search?: string
  sort_by?: 'date' | 'amount' | 'category'
  sort_order?: 'asc' | 'desc'
  page?: number
  size?: number
}

const buildTransactionQuery = (params?: TransactionQueryParams): URLSearchParams => {
  const query = new URLSearchParams()
  if (params) {
    if (params.type) query.append('type', params.type)
    if (params.category_id) query.append('category_id', params.category_id.toString())
    if (params.date_from) query.append('date_from', params.date_from)
    if (params.date_to) query.append('date_to', params.date_to)
    if (params.search) query.append('search', params.search)
    if (params.sort_by) query.append('sort_by', params.sort_by)
    if (params.sort_order) query.append('sort_order', params.sort_order)
    if (params.page) query.append('page', params.page.toString())
    if (params.size) query.append('size', params.size.toString())
  }
  return query
}

export const getTransactions = async (
  params?: TransactionQueryParams,
): Promise<{ items: TransactionRead[]; total: number; page: number; size: number }> => {
  const qs = buildTransactionQuery(params).toString()
  const res = await apiFetch(`/transactions${qs ? `?${qs}` : ''}`)

  if (!res.ok) {
    throw new Error('Failed to fetch transactions')
  }

  return res.json()
}

export const createTransaction = async (data: TransactionCreate): Promise<TransactionRead> => {
  const res = await apiFetch('/transactions', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  })

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}))
    throw new Error(errorData.detail || 'Failed to create transaction')
  }

  return res.json()
}

export const getTransaction = async (id: number): Promise<TransactionRead> => {
  const res = await apiFetch(`/transactions/${id}`)

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}))
    throw new Error(errorData.detail || 'Failed to fetch transaction')
  }

  return res.json()
}

export const updateTransaction = async (id: number, data: Partial<TransactionCreate>): Promise<TransactionRead> => {
  const res = await apiFetch(`/transactions/${id}`, {
    method: 'PATCH',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  })

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}))
    throw new Error(errorData.detail || 'Failed to update transaction')
  }

  return res.json()
}

export const deleteTransaction = async (id: number): Promise<void> => {
  const res = await apiFetch(`/transactions/${id}`, {
    method: 'DELETE',
  })

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}))
    throw new Error(errorData.detail || 'Failed to delete transaction')
  }
}

const extractErrorDetail = (data: unknown): string | null => {
  if (data && typeof data === 'object' && 'detail' in data) {
    const detail = (data as { detail?: unknown }).detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) {
      const first = detail[0] as { msg?: unknown } | undefined
      if (first && typeof first.msg === 'string') return first.msg
    }
  }
  return null
}

// Export
export const exportTransactions = async (
  params: TransactionQueryParams | undefined,
  format: 'csv' | 'xlsx',
): Promise<void> => {
  const query = buildTransactionQuery(params)
  query.set('format', format)

  const res = await apiFetch(`/export/transactions?${query.toString()}`)

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}))
    throw new Error(extractErrorDetail(errorData) || `Export failed (${res.status})`)
  }

  const blob = await res.blob()
  const disposition = res.headers.get('Content-Disposition') || ''
  const match = /filename\*?=(?:UTF-8'')?"?([^";]+)"?/i.exec(disposition)

  let filename = `transactions.${format}`
  if (match) {
    try {
      filename = decodeURIComponent(match[1])
    } catch {
      filename = match[1]
    }
  }
  filename = filename.replace(/[\\/:*?"<>|]+/g, '_')

  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}

// Notifications
export const getNotifications = async (): Promise<unknown[]> => {
  const res = await apiFetch('/notifications')

  if (!res.ok) {
    throw new Error('Failed to fetch notifications')
  }

  const data = await res.json()
  if (Array.isArray(data)) return data
  if (data && Array.isArray(data.items)) return data.items
  if (data && Array.isArray(data.notifications)) return data.notifications
  return []
}

export const clearNotifications = async (): Promise<void> => {
  const res = await apiFetch('/notifications', { method: 'DELETE' })

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}))
    throw new Error(extractErrorDetail(errorData) || 'Failed to clear notifications')
  }
}

export const getWebSocketUrl = (token: string): string => {
  const wsBase = API_URL.replace(/\/$/, '').replace(/^http/i, 'ws')
  return `${wsBase}/ws/notifications?token=${encodeURIComponent(token)}`
}
