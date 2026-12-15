import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { TransactionType, Category, Group, TransactionForm, UserRead } from '../types'
import { getCategories, createCategory, getGroups, createGroup, createTransaction, getUser } from '../services/api'
import CategoryList from '../components/CategoryList'
import GroupList from '../components/GroupList'
import CategoryForm from '../components/CategoryForm'
import GroupForm from '../components/GroupForm'
import Header from '../components/Header'

export default function AddTransaction() {
  const navigate = useNavigate()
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

  const [showCategoryForm, setShowCategoryForm] = useState(false)
  const [showGroupForm, setShowGroupForm] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [isCategorySubmitting, setIsCategorySubmitting] = useState(false)
  const [isGroupSubmitting, setIsGroupSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [user, setUser] = useState<UserRead | null>(null)

  // Fetch user on mount
  useEffect(() => {
    const fetchedUser = getUser()
    if (fetchedUser) {
      setUser(fetchedUser)
    }
  }, [])

  // Fetch categories and groups on mount
  useEffect(() => {
    const fetchData = async () => {
      try {
        const [cats, groupsData] = await Promise.all([getCategories(), getGroups()])
        setCategories(cats.map(c => ({
          id: c.id,
          name: c.name,
          type: c.type as TransactionType
        })))
        setGroups(groupsData.map(g => ({
          id: g.id,
          name: g.name,
          owner_id: g.owner_id
        })))
      } catch (err) {
        console.error('Failed to fetch categories/groups:', err)
        setError('Failed to load data')
      }
    }
    fetchData()
  }, [])

  const handleCategorySelect = (category: Category) => {
    setForm({ ...form, category_id: category.id })
  }

  const handleGroupSelect = (group: Group) => {
    setForm({ ...form, group_id: group.id })
  }

  const handleAddCategory = async (name: string, type: TransactionType) => {
    if (!name.trim()) {
      setError('Category name is required')
      return
    }
    setIsCategorySubmitting(true)
    try {
      const newCategory = await createCategory({ name, type })
      setCategories((prev) => [...prev, { id: newCategory.id, name: newCategory.name, type: newCategory.type as TransactionType }])
      setForm({ ...form, category_id: newCategory.id })
      setShowCategoryForm(false)
      setError('')
    } catch (err) {
      console.error('Failed to add category:', err)
      setError('Failed to create category')
    } finally {
      setIsCategorySubmitting(false)
    }
  }

  const handleCancelCategory = () => {
    setShowCategoryForm(false)
    // Refetch categories in case another category was added elsewhere
    getCategories().then(cats => 
      setCategories(cats.map(c => ({ id: c.id, name: c.name, type: c.type as TransactionType })))
    )
  }

  const handleAddGroup = async (name: string) => {
    if (!name.trim()) {
      setError('Group name is required')
      return
    }
    setIsGroupSubmitting(true)
    try {
      const newGroup = await createGroup({ name })
      setGroups((prev) => [...prev, { id: newGroup.id, name: newGroup.name, owner_id: newGroup.owner_id }])
      setForm({ ...form, group_id: newGroup.id })
      setShowGroupForm(false)
      setError('')
    } catch (err) {
      console.error('Failed to add group:', err)
      setError('Failed to create group')
    } finally {
      setIsGroupSubmitting(false)
    }
  }

  const handleCancelGroup = () => {
    setShowGroupForm(false)
    // Refetch groups in case another group was added elsewhere
    getGroups().then(gr => 
      setGroups(gr.map(g => ({ id: g.id, name: g.name, owner_id: g.owner_id })))
    )
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    
  // Basic validation
  if (!form.title.trim()) {
    alert('Title is required')
    return
  }
  if (!form.amount || parseFloat(form.amount) <= 0) {
    alert('Please enter a valid amount')
    return
  }
  if (!form.category_id) {
    alert('Please select a category')
    return
  }

  try {
    setIsSubmitting(true)
    await createTransaction({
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
    console.error('Failed to add transaction:', err)
    setError('Failed to add transaction')
  } finally {
    setIsSubmitting(false)
  }
  }

  const handleChange = (field: keyof TransactionForm, value: string | number) => {
    setForm({ ...form, [field]: value })
  }

  if (showCategoryForm) {
    return <CategoryForm onSubmit={handleAddCategory} onCancel={handleCancelCategory} />
  }

  if (showGroupForm) {
    return <GroupForm onSubmit={handleAddGroup} onCancel={handleCancelGroup} />
  }

  if (!user) {
    return <div>Loading...</div>
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Header user={user} />
      
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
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

          {error && <div className="bg-red-50 border border-red-200 rounded-md p-3">
            <p className="text-sm text-red-600">{error}</p>
          </div>}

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
              categories={categories.length > 0 ? categories : []}
              onSelect={handleCategorySelect}
              onAddNew={() => setShowCategoryForm(true)}
              selectedId={form.category_id as number | undefined}
            />
            {categories.length === 0 && (
              <p className="text-sm text-gray-500 mt-2">No categories yet. Add one to continue.</p>
            )}
          </div>

          {/* Group */}
          <div className="bg-white shadow rounded-lg p-6">
            <GroupList
              groups={groups.length > 0 ? groups : []}
              onSelect={handleGroupSelect}
              onAddNew={() => setShowGroupForm(true)}
              selectedId={form.group_id as number | undefined}
            />
            {groups.length === 0 && (
              <p className="text-sm text-gray-500 mt-2">No groups yet. Add one to continue.</p>
            )}
          </div>

          {/* Actions */}
          <div className="flex space-x-4">
            <button
              type="submit"
              disabled={isSubmitting}
              className="flex-1 bg-indigo-600 text-white py-3 px-4 rounded-md hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 disabled:bg-indigo-400"
            >
              {isSubmitting ? 'Saving...' : 'Save Transaction'}
            </button>
            <button
              type="button"
              onClick={() => navigate('/transactions')}
              className="flex-1 bg-gray-600 text-white py-3 px-4 rounded-md hover:bg-gray-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-gray-500"
            >
              Cancel
            </button>
          </div>
        </form>
      </main>
    </div>
  )
}
