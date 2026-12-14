export interface UserRead {
  id: number
  first_name: string
  last_name: string
  username: string
  is_active: boolean
  created_at: string
  owner_id?: number
}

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

export type TransactionType = 'income' | 'expense'

export interface Category {
  id: number
  name: string
  type: TransactionType
  user_id?: number
  is_system?: boolean
  created_at?: string
}

export interface Group {
  id: number
  name: string
  owner_id: number | 'current'
  created_at?: string
}

export interface Transaction {
  id: number
  title: string
  description?: string
  type: TransactionType
  amount: number
  transaction_date: string
  category_id: number
  group_id?: number | null
  created_at?: string
}

export interface TransactionForm {
  title: string
  description: string
  type: TransactionType
  amount: string
  transaction_date: string
  category_id: number | ''
  group_id: number | ''
}
