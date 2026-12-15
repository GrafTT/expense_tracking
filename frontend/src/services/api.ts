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
  saveTokens({ access_token, refresh_token, access_expires_at: '', refresh_expires_at: '' })
  localStorage.setItem('user', JSON.stringify(user))
  return { access_token, refresh_token, user }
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

export const getUser = (): UserRead | null => {
  const userStr = localStorage.getItem('user')
  if (!userStr) return null
  try {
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
  const token = getAccessToken()
  if (!token) throw new Error('No access token')

  let url = `${API_URL}/categories`
  if (type) {
    url += `?type=${type}`
  }

  const res = await fetch(url, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  })

  if (!res.ok) {
    throw new Error('Failed to fetch categories')
  }

  const data = await res.json()
  // API returns PaginatedResponse with items array
  return data.items || data
}

export const createCategory = async (data: CategoryCreate): Promise<CategoryRead> => {
  const token = getAccessToken()
  if (!token) throw new Error('No access token')

  const res = await fetch(`${API_URL}/categories`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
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
  const token = getAccessToken()
  if (!token) throw new Error('No access token')

  const res = await fetch(`${API_URL}/categories/${id}`, {
    method: 'PATCH',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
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
  const token = getAccessToken()
  if (!token) throw new Error('No access token')

  const res = await fetch(`${API_URL}/categories/${id}`, {
    method: 'DELETE',
    headers: {
      Authorization: `Bearer ${token}`,
    },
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
  const token = getAccessToken()
  if (!token) throw new Error('No access token')

  const res = await fetch(`${API_URL}/groups`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  })

  if (!res.ok) {
    throw new Error('Failed to fetch groups')
  }

  const data = await res.json()
  // API returns PaginatedResponse with items array
  return data.items || data
}

export const createGroup = async (data: GroupCreate): Promise<GroupRead> => {
  const token = getAccessToken()
  if (!token) throw new Error('No access token')

  const res = await fetch(`${API_URL}/groups`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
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
  const token = getAccessToken()
  if (!token) throw new Error('No access token')

  const res = await fetch(`${API_URL}/groups/${id}`, {
    method: 'PATCH',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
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
  const token = getAccessToken()
  if (!token) throw new Error('No access token')

  const res = await fetch(`${API_URL}/groups/${id}`, {
    method: 'DELETE',
    headers: {
      Authorization: `Bearer ${token}`,
    },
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

export const getTransactions = async (params?: {
  type?: TransactionType
  category_id?: number
  date_from?: string
  date_to?: string
  search?: string
  sort_by?: 'date' | 'amount' | 'category'
  sort_order?: 'asc' | 'desc'
  page?: number
  size?: number
}): Promise<{ items: TransactionRead[]; total: number; page: number; size: number }> => {
  const token = getAccessToken()
  if (!token) throw new Error('No access token')

  const url = new URL(`${API_URL}/transactions`)
  if (params) {
    if (params.type) url.searchParams.append('type', params.type)
    if (params.category_id) url.searchParams.append('category_id', params.category_id.toString())
    if (params.date_from) url.searchParams.append('date_from', params.date_from)
    if (params.date_to) url.searchParams.append('date_to', params.date_to)
    if (params.search) url.searchParams.append('search', params.search)
    if (params.sort_by) url.searchParams.append('sort_by', params.sort_by)
    if (params.sort_order) url.searchParams.append('sort_order', params.sort_order)
    if (params.page) url.searchParams.append('page', params.page.toString())
    if (params.size) url.searchParams.append('size', params.size.toString())
  }

  const res = await fetch(url.toString(), {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  })

  if (!res.ok) {
    throw new Error('Failed to fetch transactions')
  }

  return res.json()
}

export const createTransaction = async (data: TransactionCreate): Promise<TransactionRead> => {
  const token = getAccessToken()
  if (!token) throw new Error('No access token')

  const res = await fetch(`${API_URL}/transactions`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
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
  const token = getAccessToken()
  if (!token) throw new Error('No access token')

  const res = await fetch(`${API_URL}/transactions/${id}`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  })

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}))
    throw new Error(errorData.detail || 'Failed to fetch transaction')
  }

  return res.json()
}

export const updateTransaction = async (id: number, data: Partial<TransactionCreate>): Promise<TransactionRead> => {
  const token = getAccessToken()
  if (!token) throw new Error('No access token')

  const res = await fetch(`${API_URL}/transactions/${id}`, {
    method: 'PATCH',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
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
  const token = getAccessToken()
  if (!token) throw new Error('No access token')

  const res = await fetch(`${API_URL}/transactions/${id}`, {
    method: 'DELETE',
    headers: {
      Authorization: `Bearer ${token}`,
    },
  })

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}))
    throw new Error(errorData.detail || 'Failed to delete transaction')
  }
}
