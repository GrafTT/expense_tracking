import { useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { clearTokens, getAccessToken } from '../services/api'

interface AuthGuardProps {
  children: React.ReactNode
}

export default function AuthGuard({ children }: AuthGuardProps) {
  const navigate = useNavigate()
  const token = getAccessToken()

  // Redirect to login if no token on mount
  useEffect(() => {
    if (!token && window.location.pathname !== '/' && window.location.pathname !== '/login' && window.location.pathname !== '/register') {
      navigate('/login', { replace: true })
    }
  }, [token, navigate])

  // Listen for custom 401 event
  useEffect(() => {
    const onAuthError = () => {
      clearTokens()
      navigate('/login', { replace: true })
    }
    window.addEventListener('auth-401', onAuthError)
    return () => window.removeEventListener('auth-401', onAuthError)
  }, [navigate])

  // Override fetch to catch 401 errors globally
  useEffect(() => {
    const originalFetch = window.fetch

    window.fetch = async (...args) => {
      const [resource, config] = args
      const response = await originalFetch(resource, config)

      if (response.status === 401) {
        clearTokens()
        navigate('/login', { replace: true })
        window.dispatchEvent(new Event('auth-401'))
      }

      return response
    }

    return () => {
      window.fetch = originalFetch
    }
  }, [navigate])

  return <>{children}</>
}
