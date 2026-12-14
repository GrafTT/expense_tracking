import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { TransactionType, Category, Group, TransactionForm } from '../types'
import CategoryList from '../components/CategoryList'
import GroupList from '../components/GroupList'
import CategoryForm from '../components/CategoryForm'
import GroupForm from '../components/GroupForm'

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

  // Mock data for demo
  const mockCategories: Category[] = [
    { id: 1, name: 'Food', type: 'expense' },
    { id: 2, name: 'Transport', type: 'expense' },
    { id: 3, name: 'Salary', type: 'income' },
  ]
  const mockGroups: Group[] = [
    { id: 1, name: 'Family', owner_id: 1 },
  ]

  const handleCategorySelect = (category: Category) => {
    setForm({ ...form, category_id: category.id })
  }

  const handleGroupSelect = (group: Group) => {
    setForm({ ...form, group_id: group.id })
  }

  const handleAddCategory = async (name: string, type: TransactionType) => {
    try {
      const newCategory: Category = {
        id: categories.length + 1,
        name,
        type,
      }
      setCategories([...categories, newCategory])
      setForm({ ...form, category_id: newCategory.id })
      setShowCategoryForm(false)
    } catch (err) {
      console.error('Failed to add category:', err)
    }
  }

  const handleAddGroup = async (name: string) => {
    try {
      const newGroup: Group = {
        id: groups.length + 1,
        name,
        owner_id: 'current',
      }
      setGroups([...groups, newGroup])
      setForm({ ...form, group_id: newGroup.id })
      setShowGroupForm(false)
    } catch (err) {
      console.error('Failed to add group:', err)
    }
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
      // Here you would call the API
      console.log('Transaction data:', form)
      // await addTransaction(form)
      navigate('/profile')
    } catch (err) {
      console.error('Failed to add transaction:', err)
      alert('Failed to add transaction')
    }
  }

  const handleChange = (field: keyof TransactionForm, value: string | number) => {
    setForm({ ...form, [field]: value })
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
          <h1 className="text-2xl font-bold text-gray-900">Add Transaction</h1>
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
              categories={categories.length > 0 ? categories : mockCategories}
              onSelect={handleCategorySelect}
              onAddNew={() => setShowCategoryForm(true)}
              selectedId={form.category_id as number | undefined}
            />
          </div>

          {/* Group */}
          <div className="bg-white shadow rounded-lg p-6">
            <GroupList
              groups={groups.length > 0 ? groups : mockGroups}
              onSelect={handleGroupSelect}
              onAddNew={() => setShowGroupForm(true)}
              selectedId={form.group_id as number | undefined}
            />
          </div>

          {/* Actions */}
          <div className="flex space-x-4">
            <button
              type="submit"
              className="flex-1 bg-indigo-600 text-white py-3 px-4 rounded-md hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500"
            >
              Save Transaction
            </button>
            <button
              type="button"
              onClick={() => navigate('/profile')}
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
