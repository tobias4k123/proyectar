// La tarjeta "Su carrera", con el selector para cambiar de carrera y el aviso de correlatividades
// de ejemplo. Aparece en Inicio (Dashboard.jsx) y en Mi Carrera.

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Info } from 'lucide-react'
import * as api from '../lib/apiClient'
import { useAuthStore } from '../store/useAuthStore'
import { useUsuarioActual } from '../lib/useUsuarioActual'

function CarreraActual({ onCambio }) {
  const token = useAuthStore((state) => state.token)
  const queryClient = useQueryClient()
  const usuario = useUsuarioActual()
  const carreras = useQuery({ queryKey: ['carreras'], queryFn: api.listarCarreras })

  // Cambiar de carrera: PUT /alumnos/me/carrera. La respuesta trae el usuario actualizado y lo guardamos
  // directo en la memoria. Después marcamos como viejos el mapa y el resumen para que se vuelvan a pedir
  // con la carrera nueva. onCambio avisa a Mi Carrera para que limpie lo que tenía seleccionado.
  const cambio = useMutation({
    mutationFn: (carreraId) => api.cambiarCarrera(token, carreraId),
    onSuccess: (usuarioActualizado) => {
      queryClient.setQueryData(['usuario-actual'], usuarioActualizado)
      queryClient.invalidateQueries({ queryKey: ['simulacion'] })
      queryClient.invalidateQueries({ queryKey: ['grafo'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      onCambio?.()
    },
  })

  const carrera = usuario.data?.carrera

  // Mientras no sabemos la carrera del usuario no mostramos nada.
  if (!carrera) return null
  const detalle = carreras.data?.find((c) => c.id === carrera.id)

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-end justify-between gap-3 rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
        <div className="min-w-0">
          <p className="text-xs font-medium uppercase tracking-wide text-slate-500 dark:text-slate-400">
            Su carrera
          </p>
          <p className="font-semibold text-slate-900 dark:text-slate-100">{carrera.nombre}</p>
          {detalle?.plan && (
            <p className="text-xs text-slate-500 dark:text-slate-400">{detalle.plan}</p>
          )}
        </div>

        {(carreras.data?.length ?? 0) > 1 && (
          <label className="flex w-full min-w-0 flex-col gap-1 text-sm text-slate-600 dark:text-slate-400 sm:w-auto sm:flex-row sm:items-center sm:gap-2">
            Cambiar de carrera
            <select
              value={carrera.id}
              disabled={cambio.isPending}
              onChange={(event) => cambio.mutate(Number(event.target.value))}
              className="w-full min-w-0 rounded-md border border-slate-300 bg-white px-2 py-2 text-sm text-slate-900 focus:border-slate-500 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100 sm:w-80"
            >
              {carreras.data.map((opcion) => (
                <option key={opcion.id} value={opcion.id}>
                  {opcion.nombre}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>

      {cambio.isError && (
        <p className="text-sm text-[#d03b3b] dark:text-[#f87171]">{cambio.error.message}</p>
      )}

      {/* Si la carrera no tiene correlatividades oficiales (todas menos Análisis de Sistemas), avisamos que son de ejemplo. */}
      {!carrera.correlatividades_oficiales && (
        <div
          data-aviso-correlatividades
          className="flex gap-2 rounded-lg border border-amber-300/60 bg-amber-50 p-3 text-sm text-amber-900 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-200"
        >
          <Info size={16} className="mt-0.5 shrink-0" aria-hidden="true" />
          <p>
            Las materias corresponden al plan de esta carrera, pero las correlatividades son{' '}
            <strong>ilustrativas</strong>, ya que el instituto no las publica. Utilícelas solo como
            referencia y no para decidir qué cursar.
          </p>
        </div>
      )}
    </div>
  )
}

export default CarreraActual
