import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { getAccessToken, clearTokens, getCurrentUser } from '../services/api.ts'
import type { UserRead, Transaction } from '../types'
import TransactionList from '../components/TransactionList'

export default function TransactionsPage() {
  const [user, setUser] = useState<UserRead | null>(null)
  const [transactions, setTransactions] = useState<Transaction[]>([])
  const [loading, setLoading] = useState(true)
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
        
        // Mock transactions
        const mockTransactions: Transaction[] = [
          {
            id: 1,
            title: 'Grocery Shopping',
            description: 'Weekly groceries',
            type: 'expense',
            amount: 125.50,
            transaction_date: '2024-01-15',
            category_id: 1,
            group_id: 1,
          },
          {
            id: 2,
            title: 'Freelance Payment',
            description: 'Project payment',
            type: 'income',
            amount: 2500.00,
            transaction_date: '2024-01-14',
            category_id: 3,
            group_id: null,
          },
        ]
        setTransactions(mockTransactions)
      } catch {
        clearTokens()
        navigate('/login')
      } finally {
        setLoading(false)
      }
    }

    fetchData()
  }, [navigate])

  const handleDelete = (id: number) => {
    if (window.confirm('Are you sure you want to delete this transaction?')) {
      setTransactions((prev) => prev.filter((t) => t.id !== id))
    }
  }

  const handleEdit = (transaction: Transaction) => {
    navigate(`/transactions/${transaction.id}/edit`)
  }

  const handleAddTransaction = () => {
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
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 py-4 sm:px-6 lg:px-8 flex justify-between items-center">
          <h1 className="text-2xl font-bold text-gray-900">Transactions</h1>
          <div className="space-x-4">
            <button
              onClick={handleAddTransaction}
              className="text-sm bg-indigo-600 text-white px-3 py-1.5 rounded-md hover:bg-indigo-700"
            >
              + Add Transaction
            </button>
            <button
              onClick={handleLogout}
              className="text-sm text-red-600 hover:text-red-800 font-medium"
            >
              Logout
            </button>
          </div>
        </div>
      </header>
      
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
    return t.type === 'income' ? acc + t.amount : acc - t.amount
  }, 0)
}

function calculateTotal(transactions: Transaction[], type: 'income' | 'expense'): number {
  return transactions
    .filter((t) => t.type === type)
    .reduce((acc, t) => acc + t.amount, 0)
}
