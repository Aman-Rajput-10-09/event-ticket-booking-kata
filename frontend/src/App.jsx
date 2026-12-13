import { Navigate, Route, Routes } from 'react-router-dom'
import { Navbar } from './components/Navbar'
import { AdminRoute, ProtectedRoute } from './components/RouteGuards'
import { AuthProvider } from './context/AuthContext'
import { LoginPage } from './pages/LoginPage'
import {
  AdminPlaceholderPage,
  EventsPlaceholderPage,
  MyBookingsPlaceholderPage,
} from './pages/PlaceholderPages'
import { RegisterPage } from './pages/RegisterPage'

export default function App() {
  return (
    <AuthProvider>
      <div className="min-h-screen bg-slate-50 text-slate-900">
        <Navbar />
        <main className="mx-auto max-w-6xl px-4 py-8">
          <Routes>
            <Route path="/" element={<Navigate to="/events" replace />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />

            <Route element={<ProtectedRoute />}>
              <Route path="/events" element={<EventsPlaceholderPage />} />
              <Route path="/bookings" element={<MyBookingsPlaceholderPage />} />
            </Route>

            <Route element={<AdminRoute />}>
              <Route path="/admin" element={<AdminPlaceholderPage />} />
            </Route>

            <Route path="*" element={<Navigate to="/events" replace />} />
          </Routes>
        </main>
      </div>
    </AuthProvider>
  )
}
