import { useState } from 'react'
import type { Category, TransactionType } from '../types'
import { getAccessToken } from '../services/api'
import { useNavigate } from 'react-router-dom'

interface CategoryFormProps {
  onSubmit: (name: string, type: TransactionType) => void
  onCancel: () => void
}

export default function CategoryForm({ onSubmit, onCancel }: CategoryFormProps) {
  const navigate = useNavigate()
  const [name, setName] = useState('')
  const [type, setType] = useState<TransactionType>('expense')
  const [error, setError] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [isCategorySubmitting, setIsCategorySubmitting] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')

    if (!name.trim()) {
      setError('Category name is required')
      return
    }

    setIsCategorySubmitting(true)
    try {
      const token = getAccessToken()
      if (!token) {
        setError('Not authorized')
        return
      }

      const res = await fetch('http://localhost:8000/api/v1/categories', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ name, type }),
      })

      if (!res.ok) {
        const errorData = await res.json().catch(() => ({}))
        setError(errorData.detail || 'Failed to create category')
        return
      }

      const data = await res.json()
      onSubmit(data.name, data.type)
    } catch (err) {
      console.error('Failed to add category:', err)
      setError('Network error')
    } finally {
      setIsCategorySubmitting(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 py-4 sm:px-6 lg:px-8">
          <h1 className="text-2xl font-bold text-gray-900">Add Category</h1>
        </div>
      </header>
      <main className="max-w-2xl mx-auto px-4 py-8 sm:px-6 lg:px-8">
        <form onSubmit={handleSubmit} className="bg-white shadow rounded-lg p-6 space-y-6">
          <div>
            <label className="block text-sm font-medium text-gray-700">Category Name</label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm px-3 py-2 border"
              placeholder="e.g., Food, Transport, Utilities"
            />
            {error && <p className="mt-2 text-sm text-red-600">{error}</p>}
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700">Type</label>
            <div className="mt-2 space-x-4">
              <label className="inline-flex items-center">
                <input
                  type="radio"
                  name="type"
                  value="expense"
                  checked={type === 'expense'}
                  onChange={(e) => setType(e.target.value as TransactionType)}
                  className="form-radio text-indigo-600 focus:ring-indigo-500"
                />
                <span className="ml-2 text-sm text-gray-700">Expense</span>
              </label>
              <label className="inline-flex items-center">
                <input
                  type="radio"
                  name="type"
                  value="income"
                  checked={type === 'income'}
                  onChange={(e) => setType(e.target.value as TransactionType)}
                  className="form-radio text-indigo-600 focus:ring-indigo-500"
                />
                <span className="ml-2 text-sm text-gray-700">Income</span>
              </label>
            </div>
          </div>

          {error && <p className="mt-2 text-sm text-red-600">{error}</p>}

          <div className="flex space-x-4 pt-4">
            <button
              type="submit"
              disabled={isCategorySubmitting}
              className="flex-1 bg-indigo-600 text-white py-2 px-4 rounded-md hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 disabled:bg-indigo-400"
            >
              {isCategorySubmitting ? 'Saving...' : 'Save'}
            </button>
            <button
              type="button"
              onClick={() => onCancel()}
              className="flex-1 bg-gray-600 text-white py-2 px-4 rounded-md hover:bg-gray-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-gray-500"
            >
              Cancel
            </button>
          </div>
          <div className="mt-4">
            <button
              type="button"
              onClick={() => navigate('/transactions/add')}
              className="text-sm text-gray-600 hover:text-gray-900"
            >
              ← Back to Add Transaction
            </button>
          </div>
        </form>
      </main>
    </div>
  )
}
