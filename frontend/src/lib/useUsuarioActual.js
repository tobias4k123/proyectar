// Un atajo para pedir "¿quién soy?" (GET /auth/me) desde cualquier componente.
// Lo usan CarreraActual.jsx y Admin.jsx para saber la carrera del usuario.

import { useQuery } from '@tanstack/react-query'
import * as api from './apiClient'
import { useAuthStore } from '../store/useAuthStore'

export function useUsuarioActual() {
  const token = useAuthStore((state) => state.token)

  // queryKey ['usuario-actual']: con esa clave lo actualiza CarreraActual cuando cambiamos de carrera.
  // enabled: solo lo pedimos si hay token.
  return useQuery({
    queryKey: ['usuario-actual'],
    queryFn: () => api.obtenerUsuarioActual(token),
    enabled: Boolean(token),
  })
}
