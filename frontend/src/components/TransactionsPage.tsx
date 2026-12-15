import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  getAccessToken,
  clearTokens,
  getCurrentUser,
  getTransactions,
  deleteTransaction,
  getCategories,
  exportTransactions,
} from '../services/api'
import type { UserRead, Transaction, Category, TransactionType } from '../types'
import TransactionList from '../components/TransactionList'
import Header from '../components/Header'

export default function TransactionsPage() {
  const [user, setUser] = useState<UserRead | null>(null)
  const [transactions, setTransactions] = useState<Transaction[]>([])
  const [, setCategories] = useState<Category[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [search, setSearch] = useState('')
  const [typeFilter, setTypeFilter] = useState<'all' | TransactionType>('all')
  const [exporting, setExporting] = useState<'csv' | 'xlsx' | null>(null)

  const navigate = useNavigate()

  useEffect(() => {
    const fetchData = async () => {
      const token = getAccessToken()
      if (!token) {
        navigate('/login')
        return
      }

      try {
        const userData = await getCurrentUser()
        setUser(userData)

        const [transactionsData, categoriesData] = await Promise.all([
          getTransactions(),
          getCategories(),
        ])
        setTransactions(transactionsData.items)
        setCategories(categoriesData)
      } catch (err) {
        console.error('Failed to fetch data:', err)
        setError('Failed to load transactions')
        clearTokens()
        navigate('/login')
      } finally {
        setLoading(false)
      }
    }

    fetchData()
  }, [navigate])

  const handleDelete = async (id: number) => {
    if (!window.confirm('Are you sure you want to delete this transaction?')) {
      return
    }

    try {
      await deleteTransaction(id)
      setTransactions((prev) => prev.filter((t) => t.id !== id))
    } catch (err) {
      console.error('Failed to delete transaction:', err)
      setError('Failed to delete transaction')
    }
  }

  const handleEdit = (transaction: Transaction) => {
    navigate(`/transactions/${transaction.id}/edit`)
  }

  const handleAddTransaction = () => {
    navigate('/transactions/add')
  }

  const handleExport = async (format: 'csv' | 'xlsx') => {
    if (exporting) return
    setError('')
    setExporting(format)
    try {
      await exportTransactions(
        {
          search: search.trim() || undefined,
          type: typeFilter === 'all' ? undefined : typeFilter,
        },
        format,
      )
    } catch (err) {
      console.error('Failed to export transactions:', err)
      setError(err instanceof Error ? err.message : 'Failed to export transactions')
    } finally {
      setExporting(null)
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-gray-600">Loading...</div>
      </div>
    )
  }

  if (!user) return null

  return (
    <div className="min-h-screen bg-gray-50">
      <Header user={user} />

      <main className="max-w-4xl mx-auto px-4 py-8 sm:px-6 lg:px-8">
        {/* Summary Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
          <div className="bg-white shadow rounded-lg p-6">
            <h3 className="text-sm font-medium text-gray-500">Total Balance</h3>
            <p className="mt-2 text-3xl font-bold text-gray-900">
              ${!isNaN(calculateBalance(transactions)) ? calculateBalance(transactions).toFixed(2) : '0.00'}
            </p>
          </div>

          <div className="bg-green-50 shadow rounded-lg p-6">
            <h3 className="text-sm font-medium text-green-600">Total Income</h3>
            <p className="mt-2 text-3xl font-bold text-green-700">
              ${!isNaN(calculateTotal(transactions, 'income')) ? calculateTotal(transactions, 'income').toFixed(2) : '0.00'}
            </p>
          </div>

          <div className="bg-red-50 shadow rounded-lg p-6">
            <h3 className="text-sm font-medium text-red-600">Total Expenses</h3>
            <p className="mt-2 text-3xl font-bold text-red-700">
              ${!isNaN(calculateTotal(transactions, 'expense')) ? calculateTotal(transactions, 'expense').toFixed(2) : '0.00'}
            </p>
          </div>
        </div>

        {/* Actions */}
        <div className="mb-6 flex flex-wrap gap-3">
          <button
            onClick={handleAddTransaction}
            className="bg-indigo-600 text-white px-6 py-3 rounded-md hover:bg-indigo-700 font-medium"
          >
            + Add Transaction
          </button>
          <button
            type="button"
            onClick={() => handleExport('csv')}
            disabled={exporting !== null}
            className="bg-white text-gray-700 border border-gray-300 px-4 py-3 rounded-md hover:bg-gray-50 font-medium disabled:opacity-50"
          >
            {exporting === 'csv' ? 'Exporting CSV...' : 'Export CSV'}
          </button>
          <button
            type="button"
            onClick={() => handleExport('xlsx')}
            disabled={exporting !== null}
            className="bg-white text-gray-700 border border-gray-300 px-4 py-3 rounded-md hover:bg-gray-50 font-medium disabled:opacity-50"
          >
            {exporting === 'xlsx' ? 'Exporting XLSX...' : 'Export XLSX'}
          </button>
        </div>

        {error && (
          <div className="bg-red-50 border border-red-200 rounded-md p-3 mb-4">
            <p className="text-sm text-red-600">{error}</p>
          </div>
        )}

        <TransactionList
          transactions={transactions}
          onDelete={handleDelete}
          onEdit={handleEdit}
          search={search}
          typeFilter={typeFilter}
          onSearchChange={setSearch}
          onTypeFilterChange={setTypeFilter}
        />
      </main>
    </div>
  )
}

function calculateBalance(transactions: Transaction[]): number {
  return transactions.reduce((acc, t) => {
    const amount = typeof t.amount === 'string' ? parseFloat(t.amount) : t.amount
    return t.type === 'income' ? acc + amount : acc - amount
  }, 0)
}

function calculateTotal(transactions: Transaction[], type: 'income' | 'expense'): number {
  return transactions
    .filter((t) => t.type === type)
    .reduce((acc, t) => {
      const amount = typeof t.amount === 'string' ? parseFloat(t.amount) : t.amount
      return acc + amount
    }, 0)
}
