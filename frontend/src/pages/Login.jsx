// La pantalla de inicio de sesión.

import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useMutation } from '@tanstack/react-query'
import * as api from '../lib/apiClient'
import { useAuthStore } from '../store/useAuthStore'

function Login() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const setSesion = useAuthStore((state) => state.setSesion)
  const navigate = useNavigate()

  // Al enviar hacemos dos pedidos seguidos (apiClient.js): el login, que devuelve el token,
  // y /auth/me, para saber nombre, rol y carrera. Con eso guardamos la sesión y vamos al Inicio.
  const mutation = useMutation({
    mutationFn: async () => {
      const { access_token } = await api.login(email, password)
      const usuario = await api.obtenerUsuarioActual(access_token)
      return { access_token, usuario }
    },
    onSuccess: ({ access_token, usuario }) => {
      setSesion(access_token, usuario)
      navigate('/')
    },
  })

  // preventDefault evita que el navegador recargue la página al enviar el formulario: el envío lo hacemos nosotros.
  function handleSubmit(event) {
    event.preventDefault()
    mutation.mutate()
  }

  return (
    <section className="mx-auto max-w-sm space-y-6">
      <h1 className="text-2xl font-semibold text-slate-900 dark:text-slate-100">Iniciar sesión</h1>
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="space-y-1">
          <label htmlFor="email" className="text-sm font-medium text-slate-700 dark:text-slate-300">
            Correo electrónico
          </label>
          <input
            id="email"
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            className="w-full rounded-md border border-slate-300 dark:border-slate-700 px-3 py-2 text-sm focus:border-slate-500 focus:outline-none"
            required
          />
        </div>
        <div className="space-y-1">
          <label htmlFor="password" className="text-sm font-medium text-slate-700 dark:text-slate-300">
            Contraseña
          </label>
          <input
            id="password"
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            className="w-full rounded-md border border-slate-300 dark:border-slate-700 px-3 py-2 text-sm focus:border-slate-500 focus:outline-none"
            required
          />
        </div>

        {/* Si algo falla, mostramos el mensaje que mandó el backend (por ejemplo "Correo electrónico o contraseña incorrectos"). */}
        {mutation.isError && (
          <p className="text-sm text-[#d03b3b] dark:text-[#f87171]">{mutation.error.message}</p>
        )}

        <button
          type="submit"
          disabled={mutation.isPending}
          className="w-full rounded-md bg-slate-900 dark:bg-slate-100 px-3 py-2 text-sm font-medium text-white dark:text-slate-900 hover:bg-slate-800 dark:hover:bg-white disabled:opacity-60"
        >
          {mutation.isPending ? 'Iniciando sesión…' : 'Iniciar sesión'}
        </button>
      </form>
      <p className="text-center text-sm text-slate-600 dark:text-slate-400">
        ¿No tiene una cuenta?{' '}
        <Link
          to="/registro"
          className="inline-flex min-h-10 items-center font-medium text-slate-900 dark:text-slate-100 underline sm:min-h-0"
        >
          Regístrese
        </Link>
      </p>
    </section>
  )
}

export default Login
