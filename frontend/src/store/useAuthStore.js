// La sesión del usuario (token y datos), guardada con Zustand. Cualquier componente la lee con useAuthStore.

import { create } from 'zustand'
import { persist } from 'zustand/middleware'

// persist la guarda en el localStorage del navegador con el nombre 'proyectar-auth':
// por eso si recargamos la página seguimos logueados.
export const useAuthStore = create(
  persist(
    (set) => ({
      token: null,
      usuario: null,
      isAuthenticated: false,

      // setSesion la llaman Login y Register después de entrar; logout la llaman MainLayout y apiClient.js (si llega un 401).
      setSesion: (token, usuario) => set({ token, usuario, isAuthenticated: true }),
      logout: () => set({ token: null, usuario: null, isAuthenticated: false }),
    }),
    { name: 'proyectar-auth' },
  ),
)
