import { Navigate, Outlet } from 'react-router-dom'
import { Spin } from 'antd'
import { useAuth } from '../auth/AuthContext'

interface Props {
  roles?: string[]
}

export default function ProtectedRoute({ roles }: Props) {
  const { user, loading } = useAuth()

  if (loading) {
    return (
      <div className="page-loading">
        <Spin size="large" tip="正在验证登录状态..." />
      </div>
    )
  }

  if (!user) {
    return <Navigate to="/login" replace />
  }

  if (roles && !roles.includes(user.role)) {
    return <Navigate to="/" replace />
  }

  return <Outlet />
}
