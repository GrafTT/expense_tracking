import { useState } from 'react'
import type { Group } from '../types'
import { getAccessToken } from '../services/api'
import { useNavigate } from 'react-router-dom'

interface GroupFormProps {
  onSubmit: (name: string) => void
  onCancel: () => void
}

export default function GroupForm({ onSubmit, onCancel }: GroupFormProps) {
  const navigate = useNavigate()
  const [name, setName] = useState('')
  const [error, setError] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [isGroupSubmitting, setIsGroupSubmitting] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')

    if (!name.trim()) {
      setError('Group name is required')
      return
    }

    setIsGroupSubmitting(true)
    try {
      const token = getAccessToken()
      if (!token) {
        setError('Not authorized')
        return
      }

      const res = await fetch('http://localhost:8000/api/v1/groups', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ name }),
      })

      if (!res.ok) {
        const errorData = await res.json().catch(() => ({}))
        setError(errorData.detail || 'Failed to create group')
        return
      }

      const data = await res.json()
      onSubmit(data.name)
    } catch (err) {
      console.error('Failed to create group:', err)
      setError('Network error')
    } finally {
      setIsGroupSubmitting(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 py-4 sm:px-6 lg:px-8">
          <h1 className="text-2xl font-bold text-gray-900">Create Group</h1>
        </div>
      </header>
      <main className="max-w-2xl mx-auto px-4 py-8 sm:px-6 lg:px-8">
        <form onSubmit={handleSubmit} className="bg-white shadow rounded-lg p-6 space-y-6">
          <div>
            <label className="block text-sm font-medium text-gray-700">Group Name</label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm px-3 py-2 border"
              placeholder="e.g., Family, Roommates, Project"
            />
            {error && <p className="mt-2 text-sm text-red-600">{error}</p>}
          </div>

          {error && <p className="mt-2 text-sm text-red-600">{error}</p>}

          <div className="flex space-x-4 pt-4">
            <button
              type="submit"
              disabled={isGroupSubmitting}
              className="flex-1 bg-indigo-600 text-white py-2 px-4 rounded-md hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 disabled:bg-indigo-400"
            >
              {isGroupSubmitting ? 'Creating...' : 'Create'}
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
