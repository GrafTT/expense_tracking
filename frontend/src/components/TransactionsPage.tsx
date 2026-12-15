import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { getAccessToken, clearTokens, getCurrentUser, getTransactions, deleteTransaction, getCategories } from '../services/api'
import type { UserRead, Transaction, Category } from '../types'
import TransactionList from '../components/TransactionList'
import Header from '../components/Header'

export default function TransactionsPage() {
  const [user, setUser] = useState<UserRead | null>(null)
  const [transactions, setTransactions] = useState<Transaction[]>([])
  const [categories, setCategories] = useState<Category[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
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
        
        // Fetch real transactions and categories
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
    if (categories.length === 0) {
      alert('Please add at least one category first')
      return
    }
    navigate('/transactions/add')
  }

  const handleLogout = () => {
    clearTokens()
    navigate('/login')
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
              ${calculateBalance(transactions).toFixed(2)}
            </p>
          </div>
          
          <div className="bg-green-50 shadow rounded-lg p-6">
            <h3 className="text-sm font-medium text-green-600">Total Income</h3>
            <p className="mt-2 text-3xl font-bold text-green-700">
              ${calculateTotal(transactions, 'income').toFixed(2)}
            </p>
          </div>
          
          <div className="bg-red-50 shadow rounded-lg p-6">
            <h3 className="text-sm font-medium text-red-600">Total Expenses</h3>
            <p className="mt-2 text-3xl font-bold text-red-700">
              ${calculateTotal(transactions, 'expense').toFixed(2)}
            </p>
          </div>
        </div>

        {/* Transaction List */}
          {error && <div className="bg-red-50 border border-red-200 rounded-md p-3 mb-4">
            <p className="text-sm text-red-600">{error}</p>
          </div>}
          
          <TransactionList
            transactions={transactions}
            onDelete={handleDelete}
            onEdit={handleEdit}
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
