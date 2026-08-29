import { Navigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function ProtectedRoute({ children }) {
  const { user, loading } = useAuth()
  if (loading) return (
    <div className="min-h-screen flex items-center justify-center bg-[#0f0f1a]">
      <div className="text-indigo-400 text-lg animate-pulse">Loading...</div>
    </div>
  )
  return user ? children : <Navigate to="/login" />
}
