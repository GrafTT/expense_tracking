import { useState } from 'react'
import type { Group } from '../types'

interface GroupListProps {
  groups: Group[]
  onSelect: (group: Group) => void
  onAddNew: () => void
  selectedId?: number
}

export default function GroupList({
  groups,
  onSelect,
  onAddNew,
  selectedId,
}: GroupListProps) {
  const [filter, setFilter] = useState('')

  const filteredGroups = groups.filter((grp) =>
    grp.name.toLowerCase().includes(filter.toLowerCase())
  )

  return (
    <div className="bg-white shadow rounded-lg p-6">
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-lg font-semibold text-gray-900">Groups</h2>
        <button
          type="button"
          onClick={onAddNew}
          className="text-sm bg-indigo-600 text-white px-3 py-1 rounded-md hover:bg-indigo-700"
        >
          + Create Group
        </button>
      </div>

      <input
        type="text"
        placeholder="Search groups..."
        value={filter}
        onChange={(e) => setFilter(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === 'Enter') e.preventDefault()
        }}
        className="w-full mb-4 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-500"
      />

      <div className="space-y-2">
        {filteredGroups.length === 0 ? (
          <p className="text-gray-500 text-center py-4">No groups found</p>
        ) : (
          filteredGroups.map((group) => (
            <div
              key={group.id}
              onClick={() => onSelect(group)}
              className={`p-3 rounded-md cursor-pointer transition-colors ${
                selectedId === group.id
                  ? 'bg-indigo-50 border border-indigo-500'
                  : 'hover:bg-gray-50 border border-transparent'
              }`}
            >
              <div className="flex justify-between items-center">
                <span className="text-gray-900 font-medium">{group.name}</span>
                <span className="text-xs text-gray-500">
                  {typeof group.owner_id === 'number' ? 'Owner' : 'Member'}
                </span>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
