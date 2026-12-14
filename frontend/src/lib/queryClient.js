// La configuración de TanStack Query, la "memoria" de lo que trajimos de la API. Lo usan main.jsx,
// MainLayout (para vaciarla al cerrar sesión) y apiClient.js.

import { QueryClient } from '@tanstack/react-query'

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // Durante 60 segundos un dato se considera fresco y no se vuelve a pedir. Si un pedido falla, se reintenta una vez.
      staleTime: 60 * 1000,
      retry: 1,
    },
  },
})
