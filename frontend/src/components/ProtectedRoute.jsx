// El portero de las pantallas privadas (App.jsx): si no hay sesión, nos manda al login.
// Ojo: esto es solo comodidad. La seguridad de verdad está en el backend, que pide el token en cada ruta.

import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuthStore } from '../store/useAuthStore'

// Outlet es "mostrá la pantalla que corresponde". En state anotamos de dónde veníamos (hoy el login igual nos lleva al Inicio).
function ProtectedRoute() {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated)
  const location = useLocation()

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />
  }

  return <Outlet />
}

export default ProtectedRoute
