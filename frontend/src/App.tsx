import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './auth/AuthContext'
import ProtectedRoute from './components/ProtectedRoute'
import MainLayout from './layouts/MainLayout'
import DashboardPage from './pages/DashboardPage'
import LoginPage from './pages/LoginPage'
import TicketPage from './pages/TicketPage'
import AssistantPage from './pages/AssistantPage'
import KnowledgePage from './pages/KnowledgePage'
import LogsPage from './pages/LogsPage'
import UsersPage from './pages/UsersPage'

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />

          <Route element={<ProtectedRoute />}>
            <Route element={<MainLayout />}>
              <Route index element={<DashboardPage />} />
              <Route path="tickets" element={<TicketPage />} />
              <Route path="assistant" element={<AssistantPage />} />

              <Route element={<ProtectedRoute roles={['admin']} />}>
                <Route path="knowledge" element={<KnowledgePage />} />
                <Route path="logs" element={<LogsPage />} />
                <Route path="users" element={<UsersPage />} />
              </Route>
            </Route>
          </Route>

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}

export default App
