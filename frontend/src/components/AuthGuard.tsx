import { useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { clearTokens } from '../services/api'

interface AuthGuardProps {
  children: React.ReactNode
}

export default function AuthGuard({ children }: AuthGuardProps) {
  const navigate = useNavigate()

  useEffect(() => {
    const onAuthError = () => {
      clearTokens()
      navigate('/login', { replace: true })
    }
    window.addEventListener('auth-401', onAuthError)
    return () => window.removeEventListener('auth-401', onAuthError)
  }, [navigate])

  return <>{children}</>
}
