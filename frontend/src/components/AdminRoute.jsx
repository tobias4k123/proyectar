// El portero de /admin: si el usuario no es admin, lo manda al Inicio.
// Igual que ProtectedRoute, es solo para no mostrar la pantalla: la API igual frena a un alumno con 403.

import { Navigate, Outlet } from 'react-router-dom'
import { useAuthStore } from '../store/useAuthStore'

function AdminRoute() {
  const usuario = useAuthStore((state) => state.usuario)

  if (usuario?.rol !== 'admin') {
    return <Navigate to="/" replace />
  }

  return <Outlet />
}

export default AdminRoute
