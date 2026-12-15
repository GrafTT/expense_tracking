import { useEffect, useRef, useState, useSyncExternalStore } from 'react'
import {
  clearAllNotifications,
  getNotificationsSnapshot,
  startNotifications,
  subscribeNotifications,
} from '../services/notifications'

const formatTimestamp = (value: string): string => {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString('ru-RU', {
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export default function NotificationsBell() {
  const snapshot = useSyncExternalStore(subscribeNotifications, getNotificationsSnapshot)
  const [open, setOpen] = useState(false)
  const [clearing, setClearing] = useState(false)
  const containerRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    startNotifications()
  }, [])

  useEffect(() => {
    if (!open) return
    const onMouseDown = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false)
      }
    }
    document.addEventListener('mousedown', onMouseDown)
    return () => document.removeEventListener('mousedown', onMouseDown)
  }, [open])

  const handleClear = async () => {
    if (clearing) return
    setClearing(true)
    try {
      await clearAllNotifications()
    } finally {
      setClearing(false)
    }
  }

  const count = snapshot.items.length

  return (
    <div className="relative" ref={containerRef}>
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="relative inline-flex items-center justify-center p-2 rounded-md text-gray-700 hover:text-indigo-600 hover:bg-gray-100 focus:outline-none"
        aria-label="Notifications"
      >
        <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9"
          />
        </svg>
        {count > 0 && (
          <span className="absolute top-0 right-0 inline-flex items-center justify-center px-1.5 py-0.5 text-xs font-bold leading-none text-white bg-red-600 rounded-full">
            {count > 99 ? '99+' : count}
          </span>
        )}
      </button>

      {open && (
        <div className="absolute right-0 mt-2 w-80 max-w-[calc(100vw-2rem)] bg-white rounded-lg shadow-lg border border-gray-200 z-50">
          <div className="flex items-center justify-between px-4 py-3 border-b border-gray-200">
            <h3 className="text-sm font-semibold text-gray-900">Notifications</h3>
            <div className="flex items-center gap-3">
              <span className={`text-xs ${snapshot.connected ? 'text-green-600' : 'text-gray-400'}`}>
                {snapshot.connected ? 'Live' : 'Offline'}
              </span>
              <button
                type="button"
                onClick={handleClear}
                disabled={clearing || count === 0}
                className="text-xs text-indigo-600 hover:text-indigo-800 disabled:text-gray-400"
              >
                {clearing ? 'Clearing...' : 'Clear all'}
              </button>
            </div>
          </div>

          {snapshot.error && (
            <p className="px-4 pt-2 text-xs text-red-600">{snapshot.error}</p>
          )}

          <div className="max-h-96 overflow-y-auto">
            {snapshot.loading && count === 0 ? (
              <p className="px-4 py-6 text-sm text-gray-500 text-center">Loading...</p>
            ) : count === 0 ? (
              <p className="px-4 py-6 text-sm text-gray-500 text-center">No notifications yet</p>
            ) : (
              <ul className="divide-y divide-gray-100">
                {snapshot.items.map((item) => (
                  <li key={item.id} className="px-4 py-3">
                    <p className="text-sm font-medium text-gray-900">{item.title}</p>
                    <p className="text-sm text-gray-600 mt-0.5 break-words">{item.message}</p>
                    <p className="text-xs text-gray-400 mt-1">{formatTimestamp(item.created_at)}</p>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
