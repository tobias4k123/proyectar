// El mapa de pantallas: qué componente se muestra en cada dirección.

import { Navigate, Routes, Route } from 'react-router-dom'
import MainLayout from './layouts/MainLayout'
import ProtectedRoute from './components/ProtectedRoute'
import AdminRoute from './components/AdminRoute'
import Dashboard from './pages/Dashboard'
import MiCarrera from './pages/MiCarrera'
import Admin from './pages/Admin'
import Login from './pages/Login'
import Register from './pages/Register'

// Todo va adentro de MainLayout (el encabezado). ProtectedRoute pide sesión iniciada y AdminRoute
// además pide rol admin. /login y /registro quedan afuera porque son para entrar.
function App() {
  return (
    <Routes>
      <Route element={<MainLayout />}>
        <Route element={<ProtectedRoute />}>
          <Route path="/" element={<Dashboard />} />
          <Route path="/mi-carrera" element={<MiCarrera />} />

          {/* Estas tres pantallas ahora viven dentro de Mi Carrera. Dejamos las direcciones viejas
             redirigiendo, así no se rompe ningún enlace guardado. */}
          <Route path="/plan-de-estudios" element={<Navigate to="/mi-carrera" replace />} />
          <Route path="/historial" element={<Navigate to="/mi-carrera" replace />} />
          <Route path="/ruta-critica" element={<Navigate to="/mi-carrera" replace />} />

          <Route element={<AdminRoute />}>
            <Route path="/admin" element={<Admin />} />
          </Route>
        </Route>
        <Route path="/login" element={<Login />} />
        <Route path="/registro" element={<Register />} />
      </Route>
    </Routes>
  )
}

export default App
