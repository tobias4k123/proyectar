// El marco de todas las pantallas: el encabezado con el menú, el botón de tema y cerrar sesión.
// La pantalla de cada dirección aparece abajo, donde está el <Outlet /> (App.jsx decide cuál).

import { useState } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { Moon, Sun } from 'lucide-react'
import { useAuthStore } from '../store/useAuthStore'
import { queryClient } from '../lib/queryClient'
import { aplicarTema, temaInicial } from '../lib/tema'

// Mi Carrera usa todo el ancho porque el mapa es grande; las demás quedan centradas.
const RUTAS_ANCHO_COMPLETO = ['/mi-carrera']

// El menú. Si el usuario es admin le sumamos "Administración" (más abajo, en itemsDeNav).
const navItems = [
  { to: '/', label: 'Inicio', end: true },
  { to: '/mi-carrera', label: 'Mi Carrera' },
]

function MainLayout() {
  const usuario = useAuthStore((state) => state.usuario)
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated)
  const logout = useAuthStore((state) => state.logout)
  const navigate = useNavigate()
  const location = useLocation()
  const anchoCompleto = RUTAS_ANCHO_COMPLETO.includes(location.pathname)

  const [tema, setTema] = useState(temaInicial)

  // El botón del sol y la luna: cambia el tema con lib/tema.js.
  function alternarTema() {
    const siguiente = tema === 'oscuro' ? 'claro' : 'oscuro'
    aplicarTema(siguiente)
    setTema(siguiente)
  }

  const itemsDeNav =
    usuario?.rol === 'admin' ? [...navItems, { to: '/admin', label: 'Administración' }] : navItems

  // Cerrar sesión: borramos la sesión (useAuthStore) y la memoria de TanStack Query, así el próximo
  // usuario no ve datos del anterior. El token no se guarda en el servidor, así que con esto alcanza.
  function handleLogout() {
    logout()
    queryClient.clear()
    navigate('/login')
  }

  return (
    <div className="flex min-h-svh flex-col bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100">
      <header className="border-b border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
        <div
          className={`mx-auto flex flex-wrap items-center justify-between gap-x-4 gap-y-2 px-6 py-4 ${
            anchoCompleto ? '' : 'max-w-7xl'
          }`}
        >
          <span className="text-lg font-semibold tracking-tight">ProyectAR</span>

          {isAuthenticated && (
            <nav className="order-last flex w-full flex-wrap gap-1 lg:order-none lg:w-auto">
              {itemsDeNav.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.end}
                  className={({ isActive }) =>
                    `rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                      isActive
                        ? 'bg-slate-900 dark:bg-slate-100 text-white dark:text-slate-900'
                        : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800'
                    }`
                  }
                >
                  {item.label}
                </NavLink>
              ))}
            </nav>
          )}

          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={alternarTema}
              aria-label={tema === 'oscuro' ? 'Pasar a modo claro' : 'Pasar a modo oscuro'}
              title={tema === 'oscuro' ? 'Modo claro' : 'Modo oscuro'}
              className="rounded-md border border-slate-300 p-2 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-400 dark:hover:bg-slate-800"
            >
              {tema === 'oscuro' ? (
                <Sun size={16} aria-hidden="true" />
              ) : (
                <Moon size={16} aria-hidden="true" />
              )}
            </button>

            {isAuthenticated ? (
              <>
                <span className="text-sm text-slate-600 dark:text-slate-400">{usuario?.nombre}</span>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="rounded-md border border-slate-300 dark:border-slate-700 px-3 py-2 text-sm font-medium text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
                >
                  Cerrar sesión
                </button>
              </>
            ) : (
              <NavLink
                to="/login"
                className="rounded-md border border-slate-300 dark:border-slate-700 px-3 py-2 text-sm font-medium text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
              >
                Iniciar sesión
              </NavLink>
            )}
          </div>
        </div>
      </header>
      <main
        className={`mx-auto w-full flex-1 px-6 py-8 ${anchoCompleto ? '' : 'max-w-7xl'}`}
      >
        <Outlet />
      </main>
    </div>
  )
}

export default MainLayout
