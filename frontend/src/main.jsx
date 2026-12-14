// El punto de partida de la interfaz: index.html tiene un <div id="root"> vacío y acá montamos React adentro.

import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClient } from './lib/queryClient'
import './index.css'
import App from './App.jsx'

// Envolvemos la App con el router (las direcciones /login, /mi-carrera, etc.) y con TanStack Query,
// que guarda en memoria lo que trae la API (el cliente está en lib/queryClient.js).
createRoot(document.getElementById('root')).render(
  <StrictMode>
    <BrowserRouter>
      <QueryClientProvider client={queryClient}>
        <App />
      </QueryClientProvider>
    </BrowserRouter>
  </StrictMode>,
)
