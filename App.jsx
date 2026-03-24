import { Routes, Route, Navigate, useLocation } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import { AuthProvider, useAuth } from './context/AuthContext'
import Sidebar from './components/Sidebar'
import { Spinner } from './components/ui/UIComponents'

import HomePage      from './pages/HomePage'
import SubmitPage    from './pages/SubmitPage'
import ReviewsPage   from './pages/ReviewsPage'
import AnalyticsPage from './pages/AnalyticsPage'
import AuthPage      from './pages/AuthPage'

/* ── Protected route wrapper ──────────────────────────────── */
function Protected({ children }) {
  const { user, loading } = useAuth()
  const location = useLocation()

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Spinner size="lg" />
      </div>
    )
  }

  if (!user) {
    return <Navigate to="/login" state={{ from: location }} replace />
  }

  return children
}

/* ── App shell with sidebar ───────────────────────────────── */
function Shell({ children }) {
  return (
    <div className="flex min-h-screen">
      <Sidebar />
      <main className="flex-1 ml-56 min-h-screen overflow-y-auto">
        {children}
      </main>
    </div>
  )
}

/* ── Router ────────────────────────────────────────────────── */
function AppRoutes() {
  return (
    <Routes>
      {/* Public */}
      <Route path="/login" element={<AuthPage />} />

      {/* Protected + sidebar */}
      <Route path="/" element={
        <Protected>
          <Shell><HomePage /></Shell>
        </Protected>
      } />
      <Route path="/submit" element={
        <Protected>
          <Shell><SubmitPage /></Shell>
        </Protected>
      } />
      <Route path="/reviews" element={
        <Protected>
          <Shell><ReviewsPage /></Shell>
        </Protected>
      } />
      <Route path="/analytics" element={
        <Protected>
          <Shell><AnalyticsPage /></Shell>
        </Protected>
      } />

      {/* Fallback */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

/* ── Root ──────────────────────────────────────────────────── */
export default function App() {
  return (
    <AuthProvider>
      <AppRoutes />
      <Toaster
        position="top-right"
        toastOptions={{
          style: {
            background: 'var(--surface-2)',
            color: '#e8eaf2',
            border: '1px solid rgba(255,255,255,0.08)',
            fontFamily: '"DM Sans", sans-serif',
            fontSize: '13px',
            borderRadius: '10px',
          },
          success: { iconTheme: { primary: '#10b981', secondary: '#0d0f14' } },
          error:   { iconTheme: { primary: '#f43f5e', secondary: '#0d0f14' } },
        }}
      />
    </AuthProvider>
  )
}
