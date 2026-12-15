import { useState } from 'react'
import type { Category } from '../types'

interface CategoryListProps {
  categories: Category[]
  onSelect: (category: Category) => void
  onAddNew: () => void
  selectedId?: number
}

export default function CategoryList({
  categories,
  onSelect,
  onAddNew,
  selectedId,
}: CategoryListProps) {
  const [filter, setFilter] = useState('')

  const filteredCategories = categories.filter((cat) =>
    cat.name.toLowerCase().includes(filter.toLowerCase())
  )

  return (
    <div className="bg-white shadow rounded-lg p-6">
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-lg font-semibold text-gray-900">Categories</h2>
        <button
          type="button"
          onClick={onAddNew}
          className="text-sm bg-indigo-600 text-white px-3 py-1 rounded-md hover:bg-indigo-700"
        >
          + Add New
        </button>
      </div>

      <input
        type="text"
        placeholder="Search categories..."
        value={filter}
        onChange={(e) => setFilter(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === 'Enter') e.preventDefault()
        }}
        className="w-full mb-4 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-500"
      />

      <div className="space-y-2">
        {filteredCategories.length === 0 ? (
          <p className="text-gray-500 text-center py-4">No categories found</p>
        ) : (
          filteredCategories.map((category) => (
            <div
              key={category.id}
              onClick={() => onSelect(category)}
              className={`flex items-center justify-between p-3 rounded-md cursor-pointer transition-colors ${
                selectedId === category.id
                  ? 'bg-indigo-50 border border-indigo-500'
                  : 'hover:bg-gray-50 border border-transparent'
              }`}
            >
              <div>
                <span
                  className={`inline-block w-2 h-2 rounded-full mr-2 ${
                    category.type === 'expense' ? 'bg-red-500' : 'bg-green-500'
                  }`}
                />
                <span className="text-gray-900 font-medium">{category.name}</span>
              </div>
              <span
                className={`text-xs px-2 py-1 rounded ${
                  category.type === 'expense'
                    ? 'bg-red-100 text-red-800'
                    : 'bg-green-100 text-green-800'
                }`}
              >
                {category.type}
              </span>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
