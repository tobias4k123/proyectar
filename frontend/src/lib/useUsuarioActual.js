import { useQuery } from '@tanstack/react-query'
import * as api from './apiClient'
import { useAuthStore } from '../store/useAuthStore'

// Los datos del usuario se piden al backend en vez de leerlos de lo que se
// guardó al iniciar sesión: la carrera puede cambiar después (y una sesión
// iniciada antes de que existieran las carreras no la tendría guardada).
export function useUsuarioActual() {
  const token = useAuthStore((state) => state.token)
  return useQuery({
    queryKey: ['usuario-actual'],
    queryFn: () => api.obtenerUsuarioActual(token),
    enabled: Boolean(token),
  })
}
