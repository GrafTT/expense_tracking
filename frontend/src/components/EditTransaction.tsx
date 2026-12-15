import { useState, useEffect, useRef } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { TransactionType, Category, Group, TransactionForm } from '../types'
import { getTransaction, updateTransaction, getCategories, getGroups } from '../services/api'
import CategoryList from '../components/CategoryList'
import GroupList from '../components/GroupList'
import CategoryForm from '../components/CategoryForm'
import GroupForm from '../components/GroupForm'

interface Transaction {
  id: number
  title: string
  description?: string
  type: TransactionType
  amount: number
  transaction_date: string
  category_id: number
  group_id?: number | null
}

export default function EditTransaction() {
  const navigate = useNavigate()
  const { id } = useParams()
  const transactionId = id ? parseInt(id, 10) : null

  const [form, setForm] = useState<TransactionForm>({
    title: '',
    description: '',
    type: 'expense',
    amount: '',
    transaction_date: new Date().toISOString().split('T')[0],
    category_id: '',
    group_id: '',
  })

  const [categories, setCategories] = useState<Category[]>([])
  const [groups, setGroups] = useState<Group[]>([])

  const [isLoading, setIsLoading] = useState(true)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [showCategoryForm, setShowCategoryForm] = useState(false)
  const [showGroupForm, setShowGroupForm] = useState(false)
  const [error, setError] = useState('')
  const submittingRef = useRef(false)

  useEffect(() => {
    const fetchData = async () => {
      if (!transactionId) {
        navigate('/transactions')
        return
      }

      try {
        const [transaction, cats, groupsData] = await Promise.all([
          getTransaction(transactionId),
          getCategories(),
          getGroups(),
        ])

        setForm({
          title: transaction.title,
          description: transaction.description || '',
          type: transaction.type,
          amount: transaction.amount.toString(),
          transaction_date: transaction.transaction_date,
          category_id: transaction.category_id,
          group_id: transaction.group_id ?? '',
        })
        setCategories(cats.map((c) => ({ id: c.id, name: c.name, type: c.type })))
        setGroups(groupsData.map((g) => ({ id: g.id, name: g.name, owner_id: g.owner_id })))
      } catch (err) {
        console.error('Failed to fetch transaction:', err)
        setError('Failed to load transaction')
        navigate('/transactions')
      } finally {
        setIsLoading(false)
      }
    }

    fetchData()
  }, [transactionId, navigate])

  const handleCategorySelect = (category: Category) => {
    setForm((prev) => ({ ...prev, category_id: category.id, type: category.type }))
  }

  const handleGroupSelect = (group: Group) => {
    setForm((prev) => ({ ...prev, group_id: group.id }))
  }

  // CategoryForm already created the category; only update local state.
  const handleAddCategory = (category: Category) => {
    setCategories((prev) => [...prev, category])
    setForm((prev) => ({ ...prev, category_id: category.id, type: category.type }))
    setShowCategoryForm(false)
  }

  // GroupForm already created the group; only update local state.
  const handleAddGroup = (group: Group) => {
    setGroups((prev) => [...prev, group])
    setForm((prev) => ({ ...prev, group_id: group.id }))
    setShowGroupForm(false)
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (submittingRef.current) return

    setError('')
    if (!form.title.trim()) {
      setError('Title is required')
      return
    }
    if (!form.amount || parseFloat(form.amount) <= 0) {
      setError('Please enter a valid amount')
      return
    }
    if (!form.category_id) {
      setError('Please select a category')
      return
    }

    submittingRef.current = true
    setIsSubmitting(true)
    try {
      await updateTransaction(transactionId!, {
        title: form.title.trim(),
        description: form.description.trim(),
        type: form.type,
        amount: parseFloat(form.amount),
        transaction_date: form.transaction_date,
        category_id: Number(form.category_id),
        group_id: form.group_id ? Number(form.group_id) : null,
      })
      navigate('/transactions')
    } catch (err) {
      console.error('Failed to update transaction:', err)
      setError(err instanceof Error ? err.message : 'Failed to update transaction')
    } finally {
      submittingRef.current = false
      setIsSubmitting(false)
    }
  }

  const handleCancel = () => {
    navigate('/transactions')
  }

  const handleChange = (field: keyof TransactionForm, value: string | number) => {
    if (field === 'type') {
      const selected = categories.find((c) => c.id === form.category_id)
      const next = { ...form, type: value as TransactionType }
      if (selected && selected.type !== value) {
        next.category_id = ''
      }
      setForm(next)
      return
    }
    setForm({ ...form, [field]: value })
  }

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-gray-600">Loading transaction...</div>
      </div>
    )
  }

  if (showCategoryForm) {
    return <CategoryForm onSubmit={handleAddCategory} onCancel={() => setShowCategoryForm(false)} />
  }

  if (showGroupForm) {
    return <GroupForm onSubmit={handleAddGroup} onCancel={() => setShowGroupForm(false)} />
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 py-4 sm:px-6 lg:px-8">
          <h1 className="text-2xl font-bold text-gray-900">Edit Transaction</h1>
        </div>
      </header>
      <main className="max-w-4xl mx-auto px-4 py-8 sm:px-6 lg:px-8">
        <form onSubmit={handleSubmit} className="space-y-6">
          {/* Transaction Type Tabs */}
          <div className="bg-white shadow rounded-lg p-6">
            <div className="flex space-x-4">
              <button
                type="button"
                onClick={() => handleChange('type', 'expense')}
                className={`flex-1 py-3 px-4 rounded-md font-medium ${
                  form.type === 'expense'
                    ? 'bg-red-600 text-white'
                    : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                }`}
              >
                Expense
              </button>
              <button
                type="button"
                onClick={() => handleChange('type', 'income')}
                className={`flex-1 py-3 px-4 rounded-md font-medium ${
                  form.type === 'income'
                    ? 'bg-green-600 text-white'
                    : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                }`}
              >
                Income
              </button>
            </div>
          </div>

          {/* Amount */}
          <div className="bg-white shadow rounded-lg p-6">
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Amount
            </label>
            <div className="relative rounded-md shadow-sm">
              <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3">
                <span className="text-gray-500 sm:text-sm">
                  {form.type === 'income' ? '+' : '-'}
                </span>
              </div>
              <input
                type="number"
                step="0.01"
                value={form.amount}
                onChange={(e) => handleChange('amount', e.target.value)}
                className="block w-full rounded-md border-gray-300 pl-10 pr-12 py-3 focus:border-indigo-500 focus:ring-indigo-500 sm:text-lg font-semibold"
                placeholder="0.00"
                required
              />
              <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center pr-3">
                <span className="text-gray-500 sm:text-sm">USD</span>
              </div>
            </div>
          </div>

          {/* Title */}
          <div className="bg-white shadow rounded-lg p-6">
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Title
            </label>
            <input
              type="text"
              value={form.title}
              onChange={(e) => handleChange('title', e.target.value)}
              className="block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm px-3 py-2 border"
              placeholder="e.g., Groceries, Uber ride"
              required
            />
          </div>

          {/* Description */}
          <div className="bg-white shadow rounded-lg p-6">
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Description
            </label>
            <textarea
              value={form.description}
              onChange={(e) => handleChange('description', e.target.value)}
              className="block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm px-3 py-2 border"
              placeholder="Optional details..."
              rows={3}
            />
          </div>

          {error && (
            <div className="bg-red-50 border border-red-200 rounded-md p-3">
              <p className="text-sm text-red-600">{error}</p>
            </div>
          )}

          {/* Date */}
          <div className="bg-white shadow rounded-lg p-6">
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Date
            </label>
            <input
              type="date"
              value={form.transaction_date}
              onChange={(e) => handleChange('transaction_date', e.target.value)}
              className="block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm px-3 py-2 border"
              required
            />
          </div>

          {/* Category */}
          <div className="bg-white shadow rounded-lg p-6">
            <CategoryList
              categories={categories}
              onSelect={handleCategorySelect}
              onAddNew={() => setShowCategoryForm(true)}
              selectedId={typeof form.category_id === 'number' ? form.category_id : undefined}
            />
            {categories.length === 0 && (
              <p className="text-sm text-gray-500 mt-2">No categories available</p>
            )}
          </div>

          {/* Group */}
          <div className="bg-white shadow rounded-lg p-6">
            <GroupList
              groups={groups}
              onSelect={handleGroupSelect}
              onAddNew={() => setShowGroupForm(true)}
              selectedId={typeof form.group_id === 'number' ? form.group_id : undefined}
            />
            {groups.length === 0 && (
              <p className="text-sm text-gray-500 mt-2">No groups available</p>
            )}
          </div>

          {/* Actions */}
          <div className="flex space-x-4">
            <button
              type="submit"
              disabled={isSubmitting}
              className="flex-1 bg-indigo-600 text-white py-3 px-4 rounded-md hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 disabled:bg-indigo-400"
            >
              {isSubmitting ? 'Saving...' : 'Save Changes'}
            </button>
            <button
              type="button"
              onClick={handleCancel}
              className="flex-1 bg-gray-600 text-white py-3 px-4 rounded-md hover:bg-gray-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-gray-500"
            >
              Cancel
            </button>
          </div>
          <div className="mt-4">
            <button
              type="button"
              onClick={() => navigate('/transactions')}
              className="text-sm text-gray-600 hover:text-gray-900"
            >
              ← Back to Transactions
            </button>
          </div>
        </form>
      </main>
    </div>
  )
}
