import {
  clearNotifications as apiClearNotifications,
  getAccessToken,
  getNotifications,
  getWebSocketUrl,
  refreshToken,
} from './api'

export interface NotificationItem {
  id: string
  type: string
  title: string
  message: string
  created_at: string
}

export interface NotificationsState {
  items: NotificationItem[]
  connected: boolean
  loading: boolean
  error: string | null
}

const MAX_ITEMS = 100

let state: NotificationsState = {
  items: [],
  connected: false,
  loading: false,
  error: null,
}

const listeners = new Set<() => void>()

const emit = () => {
  listeners.forEach((listener) => listener())
}

const setState = (patch: Partial<NotificationsState>) => {
  state = { ...state, ...patch }
  emit()
}

export const subscribeNotifications = (listener: () => void): (() => void) => {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}

export const getNotificationsSnapshot = (): NotificationsState => state

const asString = (value: unknown): string => (typeof value === 'string' ? value : '')

const humanizeType = (type: string): string => {
  const cleaned = type.replace(/[._-]+/g, ' ').trim()
  if (!cleaned) return 'Notification'
  return cleaned.charAt(0).toUpperCase() + cleaned.slice(1)
}

export const normalizeNotification = (raw: unknown): NotificationItem | null => {
  if (raw === null || raw === undefined) return null

  if (typeof raw === 'string' || typeof raw === 'number') {
    const message = String(raw).trim()
    if (!message) return null
    return {
      id: `text|${message}`,
      type: 'info',
      title: 'Notification',
      message,
      created_at: new Date().toISOString(),
    }
  }

  if (typeof raw !== 'object') return null

  const obj = raw as Record<string, unknown>
  const type = asString(obj.type) || 'info'
  if (['ping', 'pong', 'heartbeat'].includes(type.toLowerCase())) return null

  const message =
    asString(obj.message) ||
    asString(obj.text) ||
    asString(obj.detail) ||
    asString(obj.body) ||
    JSON.stringify(obj)
  const title = asString(obj.title) || humanizeType(type)
  const createdAt =
    asString(obj.created_at) ||
    asString(obj.timestamp) ||
    asString(obj.sent_at) ||
    new Date().toISOString()
  const rawId = obj.id
  const id =
    typeof rawId === 'string' || typeof rawId === 'number'
      ? `id|${rawId}`
      : `sig|${type}|${createdAt}|${message}`

  return { id, type, title, message, created_at: createdAt }
}

const toItems = (raw: unknown[]): NotificationItem[] =>
  raw
    .map(normalizeNotification)
    .filter((item): item is NotificationItem => item !== null)

const mergeItems = (incoming: NotificationItem[]): NotificationItem[] => {
  const seen = new Set<string>()
  const merged: NotificationItem[] = []
  for (const item of [...state.items, ...incoming]) {
    if (seen.has(item.id)) continue
    seen.add(item.id)
    merged.push(item)
  }
  return merged
    .sort((a, b) => {
      const ta = Date.parse(a.created_at)
      const tb = Date.parse(b.created_at)
      if (Number.isNaN(ta) || Number.isNaN(tb)) return 0
      return tb - ta
    })
    .slice(0, MAX_ITEMS)
}

const addItems = (incoming: NotificationItem[]) => {
  if (incoming.length === 0) return
  setState({ items: mergeItems(incoming) })
}

let socket: WebSocket | null = null
let reconnectTimer: number | null = null
let reconnectAttempt = 0
let started = false
let stopped = false

const clearReconnectTimer = () => {
  if (reconnectTimer !== null) {
    window.clearTimeout(reconnectTimer)
    reconnectTimer = null
  }
}

const scheduleReconnect = () => {
  if (stopped) return
  reconnectAttempt += 1
  const delay = Math.min(30000, 1000 * 2 ** Math.min(reconnectAttempt, 5))
  clearReconnectTimer()
  reconnectTimer = window.setTimeout(connect, delay)
}

function connect() {
  if (stopped || !started) return
  if (socket && (socket.readyState === WebSocket.OPEN || socket.readyState === WebSocket.CONNECTING)) {
    return
  }

  const token = getAccessToken()
  if (!token) {
    stopNotifications()
    return
  }

  clearReconnectTimer()

  let ws: WebSocket
  try {
    ws = new WebSocket(getWebSocketUrl(token))
  } catch {
    scheduleReconnect()
    return
  }
  socket = ws

  ws.onopen = () => {
    reconnectAttempt = 0
    setState({ connected: true, error: null })
  }

  ws.onmessage = (event) => {
    if (typeof event.data !== 'string') return
    try {
      const data = JSON.parse(event.data)
      const list = Array.isArray(data) ? data : [data]
      addItems(toItems(list))
    } catch {
      const item = normalizeNotification(event.data)
      if (item) addItems([item])
    }
  }

  ws.onclose = (event) => {
    if (socket === ws) socket = null
    setState({ connected: false })
    if (stopped) return

    if (event.code === 1008 || event.code === 4401) {
      void refreshToken().then((newToken) => {
        if (newToken) {
          connect()
        } else {
          stopNotifications()
        }
      })
      return
    }

    scheduleReconnect()
  }

  ws.onerror = () => {
    // onclose handles reconnection
  }
}

const loadNotifications = async () => {
  setState({ loading: true })
  try {
    const raw = await getNotifications()
    setState({ items: mergeItems(toItems(raw)), loading: false, error: null })
  } catch (err) {
    setState({
      loading: false,
      error: err instanceof Error ? err.message : 'Failed to load notifications',
    })
  }
}

export const startNotifications = () => {
  if (started) return
  started = true
  stopped = false
  void loadNotifications()
  connect()
}

export const stopNotifications = () => {
  started = false
  stopped = true
  clearReconnectTimer()
  if (socket) {
    const current = socket
    socket = null
    current.onopen = null
    current.onmessage = null
    current.onclose = null
    current.onerror = null
    current.close()
  }
  reconnectAttempt = 0
  setState({ items: [], connected: false, loading: false, error: null })
}

export const clearAllNotifications = async () => {
  try {
    await apiClearNotifications()
    setState({ items: [], error: null })
  } catch (err) {
    setState({ error: err instanceof Error ? err.message : 'Failed to clear notifications' })
  }
}

if (typeof window !== 'undefined') {
  window.addEventListener('auth-401', () => {
    stopNotifications()
  })
}
