// El formulario para crear o editar una carrera: nombre, plan y si sus correlatividades son las oficiales.
// Lo abre Admin.jsx. Marcarla como oficial hace que los alumnos dejen de ver el aviso de CarreraActual.

import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { X } from 'lucide-react'
import * as api from '../../lib/apiClient'
import { useAuthStore } from '../../store/useAuthStore'

const CAMPO =
  'w-full rounded-md border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 py-2 text-sm focus:border-slate-500 focus:outline-none'

function ModalCarrera({ carrera, onCerrar, onGuardado }) {
  const token = useAuthStore((state) => state.token)
  const esEdicion = Boolean(carrera)

  const [nombre, setNombre] = useState(carrera?.nombre ?? '')
  const [plan, setPlan] = useState(carrera?.plan ?? '')
  const [oficiales, setOficiales] = useState(carrera?.correlatividades_oficiales ?? false)

  // Si recibe una carrera es edición (PUT); si no, es una nueva (POST). Un plan vacío se manda como null.
  const mutation = useMutation({
    mutationFn: () => {
      const body = { nombre, plan: plan.trim() || null, correlatividades_oficiales: oficiales }
      return esEdicion ? api.actualizarCarrera(token, carrera.id, body) : api.crearCarrera(token, body)
    },
    onSuccess: onGuardado,
  })

  function handleSubmit(event) {
    event.preventDefault()
    mutation.mutate()
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 dark:bg-slate-950/70 p-4">
      <div className="w-full max-w-md rounded-lg bg-white dark:bg-slate-900 p-6 shadow-lg">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-lg font-semibold text-slate-900 dark:text-slate-100">
            {esEdicion ? 'Editar carrera' : 'Nueva carrera'}
          </h2>
          <button
            type="button"
            onClick={onCerrar}
            aria-label="Cerrar"
            className="text-slate-400 dark:text-slate-500 hover:text-slate-600 dark:hover:text-slate-300"
          >
            <X size={18} aria-hidden="true" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1">
            <label htmlFor="nombre-carrera" className="text-sm font-medium text-slate-700 dark:text-slate-300">
              Nombre
            </label>
            <input
              id="nombre-carrera"
              value={nombre}
              onChange={(event) => setNombre(event.target.value)}
              className={CAMPO}
              required
            />
          </div>

          <div className="space-y-1">
            <label htmlFor="plan-carrera" className="text-sm font-medium text-slate-700 dark:text-slate-300">
              Plan <span className="font-normal text-slate-400">(opcional)</span>
            </label>
            <input
              id="plan-carrera"
              value={plan}
              onChange={(event) => setPlan(event.target.value)}
              placeholder="Ej.: Plan 634 — Resolución 1328"
              className={CAMPO}
            />
          </div>

          <label className="flex items-start gap-2 text-sm text-slate-700 dark:text-slate-300">
            <input
              type="checkbox"
              checked={oficiales}
              onChange={(event) => setOficiales(event.target.checked)}
              className="mt-0.5"
            />
            <span>
              Las correlatividades cargadas son las del régimen oficial
              <span className="block text-xs text-slate-500 dark:text-slate-400">
                Si no se marca, el alumno ve un aviso de que son de ejemplo.
              </span>
            </span>
          </label>

          {mutation.isError && (
            <p className="text-sm text-[#d03b3b] dark:text-[#f87171]">{mutation.error.message}</p>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onCerrar}
              className="rounded-md border border-slate-300 dark:border-slate-700 px-3 py-2 text-sm font-medium text-slate-700 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={mutation.isPending}
              className="rounded-md bg-slate-900 dark:bg-slate-100 px-3 py-2 text-sm font-medium text-white dark:text-slate-900 hover:bg-slate-800 dark:hover:bg-white disabled:cursor-not-allowed disabled:opacity-60"
            >
              {mutation.isPending ? 'Guardando…' : 'Guardar'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

export default ModalCarrera
