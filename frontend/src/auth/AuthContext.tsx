import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import http from '../api/http'

export interface User {
  id: number
  username: string
  email: string
  role: 'admin' | 'agent' | 'customer' | string
  phone?: string | null
}

interface LoginResponse {
  access_token: string
  token_type: string
}

interface AuthContextValue {
  user: User | null
  loading: boolean
  login: (username: string, password: string) => Promise<void>
  logout: () => void
  refreshUser: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  const refreshUser = useCallback(async () => {
    const token = localStorage.getItem('supportflow_token')

    if (!token) {
      setUser(null)
      return
    }

    const response = await http.get<User>('/api/v1/users/me')
    setUser(response.data)
  }, [])

  const login = useCallback(async (username: string, password: string) => {
    const response = await http.post<LoginResponse>(
      '/api/v1/auth/login',
      { username, password },
    )

    localStorage.setItem('supportflow_token', response.data.access_token)

    try {
      const userResponse = await http.get<User>('/api/v1/users/me')
      setUser(userResponse.data)
    } catch (error) {
      localStorage.removeItem('supportflow_token')
      setUser(null)
      throw error
    }
  }, [])

  const logout = useCallback(() => {
    localStorage.removeItem('supportflow_token')
    setUser(null)
    window.location.href = '/login'
  }, [])

  useEffect(() => {
    let active = true

    const initialize = async () => {
      try {
        const token = localStorage.getItem('supportflow_token')

        if (token) {
          const response = await http.get<User>('/api/v1/users/me')
          if (active) setUser(response.data)
        }
      } catch {
        localStorage.removeItem('supportflow_token')
        if (active) setUser(null)
      } finally {
        if (active) setLoading(false)
      }
    }

    void initialize()

    return () => {
      active = false
    }
  }, [])

  const value = useMemo(
    () => ({ user, loading, login, logout, refreshUser }),
    [user, loading, login, logout, refreshUser],
  )

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)

  if (!context) {
    throw new Error('useAuth 必须在 AuthProvider 内使用')
  }

  return context
}
