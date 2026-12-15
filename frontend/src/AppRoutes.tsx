import { Routes, Route, Navigate } from 'react-router-dom'
import { getAccessToken } from './services/api.ts'
import Login from './components/Login.tsx'
import Register from './components/Register.tsx'
import Profile from './components/Profile.tsx'
import AddTransaction from './components/AddTransaction.tsx'
import TransactionsPage from './components/TransactionsPage.tsx'
import EditTransaction from './components/EditTransaction.tsx'
import AuthGuard from './components/AuthGuard.tsx'

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const token = getAccessToken()
  return token ? <>{children}</> : <Navigate to="/login" replace />
}

export default function AppRoutes() {
  return (
    <AuthGuard>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route
          path="/profile"
          element={
            <ProtectedRoute>
              <Profile />
            </ProtectedRoute>
          }
        />
        <Route
          path="/transactions"
          element={
            <ProtectedRoute>
              <TransactionsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/transactions/add"
          element={
            <ProtectedRoute>
              <AddTransaction />
            </ProtectedRoute>
          }
        />
        <Route
          path="/transactions/:id/edit"
          element={
            <ProtectedRoute>
              <EditTransaction />
            </ProtectedRoute>
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AuthGuard>
  )
}

function Home() {
  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 py-4 sm:px-6 lg:px-8 flex justify-between items-center">
          <h1 className="text-2xl font-bold text-gray-900">Expense Tracker</h1>
          <div className="space-x-4">
            <a href="/login" className="text-sm font-medium text-indigo-600 hover:text-indigo-800">
              Sign in
            </a>
            <a href="/register" className="text-sm font-medium text-indigo-600 hover:text-indigo-800">
              Sign up
            </a>
          </div>
        </div>
      </header>
      <main className="max-w-7xl mx-auto px-4 py-8 sm:px-6 lg:px-8">
        <div className="text-center py-12">
          <h2 className="text-3xl font-extrabold text-gray-900 mb-4">
            Добро пожаловать в Expense Tracker
          </h2>
          <p className="text-lg text-gray-600 max-w-2xl mx-auto">
            Приложение для отслеживания расходов и доходов. Управляйте своими финансами,
            анализируйте траты и планируйте бюджет.
          </p>
          <div className="mt-8 space-x-4">
            <a href="/login" className="inline-flex items-center px-4 py-2 border border-transparent text-base font-medium rounded-md shadow-sm text-white bg-indigo-600 hover:bg-indigo-700">
              Sign in
            </a>
            <a href="/register" className="inline-flex items-center px-4 py-2 border border-transparent text-base font-medium rounded-md shadow-sm text-white bg-indigo-600 hover:bg-indigo-700">
              Sign up
            </a>
          </div>
        </div>
      </main>
    </div>
  )
}
