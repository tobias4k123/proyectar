// La pantalla para crear una cuenta. Siempre crea un alumno: un admin solo se crea desde el servidor.

import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useMutation, useQuery } from '@tanstack/react-query'
import * as api from '../lib/apiClient'
import { useAuthStore } from '../store/useAuthStore'

function Register() {
  const [nombre, setNombre] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [carreraId, setCarreraId] = useState('')
  const setSesion = useAuthStore((state) => state.setSesion)
  const navigate = useNavigate()

  // La lista de carreras para el selector (GET /carreras, la única ruta pública de datos).
  const carreras = useQuery({ queryKey: ['carreras'], queryFn: api.listarCarreras })

  // Tres pedidos seguidos: registrarse, iniciar sesión y preguntar "¿quién soy?". Así el alumno
  // entra directo, sin tener que loguearse después de registrarse.
  const mutation = useMutation({
    mutationFn: async () => {
      await api.registrar(nombre, email, password, Number(carreraId))
      const { access_token } = await api.login(email, password)
      const usuario = await api.obtenerUsuarioActual(access_token)
      return { access_token, usuario }
    },
    onSuccess: ({ access_token, usuario }) => {
      setSesion(access_token, usuario)
      navigate('/')
    },
  })

  // Igual que en Login: frenamos la recarga del navegador y mandamos los datos con la mutation de arriba.
  function handleSubmit(event) {
    event.preventDefault()
    mutation.mutate()
  }

  return (
    <section className="mx-auto max-w-sm space-y-6">
      <h1 className="text-2xl font-semibold text-slate-900 dark:text-slate-100">Crear cuenta</h1>
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="space-y-1">
          <label htmlFor="nombre" className="text-sm font-medium text-slate-700 dark:text-slate-300">
            Nombre
          </label>
          <input
            id="nombre"
            value={nombre}
            onChange={(event) => setNombre(event.target.value)}
            className="w-full rounded-md border border-slate-300 dark:border-slate-700 px-3 py-2 text-sm focus:border-slate-500 focus:outline-none"
            required
          />
        </div>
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
          <label htmlFor="carrera" className="text-sm font-medium text-slate-700 dark:text-slate-300">
            Carrera
          </label>
          <select
            id="carrera"
            value={carreraId}
            onChange={(event) => setCarreraId(event.target.value)}
            className="w-full rounded-md border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 py-2 text-sm focus:border-slate-500 focus:outline-none"
            required
          >
            <option value="" disabled>
              {carreras.isLoading ? 'Cargando carreras…' : 'Seleccione su carrera'}
            </option>
            {(carreras.data ?? []).map((carrera) => (
              <option key={carrera.id} value={carrera.id}>
                {carrera.nombre}
              </option>
            ))}
          </select>
          {carreras.isError && (
            <p className="text-sm text-[#d03b3b] dark:text-[#f87171]">
              No fue posible cargar las carreras: {carreras.error.message}
            </p>
          )}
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

        {mutation.isError && (
          <p className="text-sm text-[#d03b3b] dark:text-[#f87171]">{mutation.error.message}</p>
        )}

        <button
          type="submit"
          disabled={mutation.isPending}
          className="w-full rounded-md bg-slate-900 dark:bg-slate-100 px-3 py-2 text-sm font-medium text-white dark:text-slate-900 hover:bg-slate-800 dark:hover:bg-white disabled:opacity-60"
        >
          {mutation.isPending ? 'Creando cuenta…' : 'Crear cuenta'}
        </button>
      </form>
      <p className="text-center text-sm text-slate-600 dark:text-slate-400">
        ¿Ya tiene una cuenta?{' '}
        <Link
          to="/login"
          className="inline-flex min-h-10 items-center font-medium text-slate-900 dark:text-slate-100 underline sm:min-h-0"
        >
          Inicie sesión
        </Link>
      </p>
    </section>
  )
}

export default Register
