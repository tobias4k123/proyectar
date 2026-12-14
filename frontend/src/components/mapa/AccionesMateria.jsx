// Los botones para cargar una materia: comenzar cursada, regular, aprobar, libre y corregir.
// Aparecen en el panel (PanelMateria) y en la lista (ListaMaterias). Todos terminan en el PUT
// o el DELETE de /alumnos/me/historial (alumnos.py), a través de apiClient.js.

import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import * as api from '../../lib/apiClient'
import { useAuthStore } from '../../store/useAuthStore'

const TACTIL = 'inline-flex items-center justify-center min-h-10 sm:min-h-0'

const estilosBotonSecundario =
  `${TACTIL} rounded-md border border-slate-300 dark:border-slate-700 px-2.5 py-1.5 text-xs font-medium text-slate-700 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-60`
const estilosBotonAprobar =
  `${TACTIL} rounded-md bg-[#0ca30c] px-2.5 py-1.5 text-xs font-medium text-white hover:bg-[#0ca30c]/90 disabled:cursor-not-allowed disabled:opacity-60`
const estilosBotonCorregir =
  `${TACTIL} rounded-md px-2.5 py-1.5 text-xs font-medium text-[#d03b3b] dark:text-[#f87171] hover:bg-[#d03b3b]/5 disabled:cursor-not-allowed disabled:opacity-60`

// Las mismas notas mínimas que el backend (alumnos.py). Las chequeamos acá para avisar antes,
// pero la regla que vale es la del servidor: si alguien se saltea esto, la API responde 400.
const NOTA_MINIMA_FINAL = 4
const NOTA_MINIMA_PROMOCION = 7

function AccionesMateria({ materia }) {
  const token = useAuthStore((state) => state.token)
  const queryClient = useQueryClient()
  const [pidiendoNota, setPidiendoNota] = useState(false)
  const [nota, setNota] = useState('')
  const [error, setError] = useState(null)

  // Cuando la API confirma, marcamos como viejos el mapa y el resumen: TanStack Query los vuelve a pedir solo.
  // Así el mapa se actualiza sin recargar la página.
  function alExito() {
    queryClient.invalidateQueries({ queryKey: ['grafo'] })
    queryClient.invalidateQueries({ queryKey: ['dashboard'] })
    queryClient.invalidateQueries({ queryKey: ['simulacion'] })
    setPidiendoNota(false)
    setNota('')
    setError(null)
  }

  // Cargar un estado (PUT) o corregir (DELETE). Si la API rechaza, mostramos su mensaje.
  const actualizar = useMutation({
    mutationFn: (cuerpo) => api.actualizarHistorial(token, cuerpo),
    onSuccess: alExito,
    onError: (err) => setError(err.message),
  })

  const eliminar = useMutation({
    mutationFn: (materiaId) => api.eliminarHistorial(token, materiaId),
    onSuccess: alExito,
    onError: (err) => setError(err.message),
  })

  const procesando = actualizar.isPending || eliminar.isPending

  // Para los estados sin nota: cursando, regular o libre.
  function cambiarEstado(estado) {
    setError(null)
    actualizar.mutate({ materia_id: materia.materia_id, estado })
  }

  // Si está cursando y aprueba, es una promoción (mínimo 7); si está regular, es un final (mínimo 4).
  const promociona = materia.estado === 'cursando'
  const notaMinima = promociona ? NOTA_MINIMA_PROMOCION : NOTA_MINIMA_FINAL

  // Validamos la nota antes de mandarla: entera, entre 1 y 10, y no menor que el mínimo.
  function confirmarAprobacion() {
    const valor = Number(nota)
    if (!Number.isInteger(valor) || valor < 1 || valor > 10) {
      setError('La nota debe ser un número entero entre 1 y 10.')
      return
    }
    if (valor < notaMinima) {
      setError(
        promociona
          ? `Para promocionar se requiere una nota de ${notaMinima} o superior. Con una nota menor, deberá rendir el examen final.`
          : `Para aprobar el examen final se requiere una nota de ${notaMinima} o superior.`,
      )
      return
    }
    setError(null)
    actualizar.mutate({ materia_id: materia.materia_id, estado: 'aprobada', nota: valor })
  }

  // Corregir borra el registro y la materia vuelve a "sin cursar". Pedimos confirmación antes.
  function corregir() {
    const confirmado = window.confirm(
      `¿Desea eliminar el registro de "${materia.nombre}"? La materia quedará sin registro y deberá cargarla nuevamente.`,
    )
    if (!confirmado) return
    setError(null)
    eliminar.mutate(materia.materia_id)
  }

  if (materia.estado === 'bloqueada') return null

  // Al aprobar mostramos el campo para la nota en lugar de los botones.
  if (pidiendoNota) {
    return (
      <div>
        <div className="flex flex-wrap items-center gap-2">
          <label htmlFor={`nota-${materia.materia_id}`} className="text-xs font-medium text-slate-700 dark:text-slate-300">
            Nota <span className="font-normal text-slate-400 dark:text-slate-500">(del {notaMinima} al 10)</span>
          </label>
          <input
            id={`nota-${materia.materia_id}`}
            type="number"
            min={notaMinima}
            max={10}
            value={nota}
            onChange={(event) => setNota(event.target.value)}
            className="w-16 min-h-10 sm:min-h-0 rounded-md border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-2 py-1 text-sm text-slate-900 dark:text-slate-100 focus:border-slate-500 focus:outline-none"
            autoFocus
          />
          <button
            type="button"
            disabled={procesando}
            onClick={confirmarAprobacion}
            className={`${TACTIL} rounded-md bg-slate-900 dark:bg-slate-100 px-2.5 py-1.5 text-xs font-medium text-white dark:text-slate-900 disabled:cursor-not-allowed disabled:opacity-60`}
          >
            Confirmar
          </button>
          <button
            type="button"
            onClick={() => {
              setPidiendoNota(false)
              setNota('')
              setError(null)
            }}
            className={estilosBotonSecundario}
          >
            Cancelar
          </button>
        </div>
        {error && <p className="mt-2 text-xs text-[#d03b3b] dark:text-[#f87171]">{error}</p>}
      </div>
    )
  }

  // Los botones que aparecen dependen del estado: son los mismos cambios que acepta el backend.
  return (
    <div>
      <div className="flex flex-wrap gap-2">
        {materia.estado === 'disponible' && (
          <button
            type="button"
            disabled={procesando}
            onClick={() => cambiarEstado('cursando')}
            className={estilosBotonSecundario}
          >
            Comenzar cursada
          </button>
        )}

        {materia.estado === 'cursando' && (
          <>
            <button
              type="button"
              disabled={procesando}
              onClick={() => cambiarEstado('regular')}
              className={estilosBotonSecundario}
            >
              Marcar regular
            </button>
            {materia.puede_promocionar && (
              <button
                type="button"
                disabled={procesando}
                onClick={() => {
                  setError(null)
                  setNota('')
                  setPidiendoNota(true)
                }}
                className={estilosBotonAprobar}
              >
                Aprobar (promoción)
              </button>
            )}
          </>
        )}

        {materia.estado === 'regular' && materia.puede_rendir_final && (
          <button
            type="button"
            disabled={procesando}
            onClick={() => {
              setError(null)
              setNota('')
              setPidiendoNota(true)
            }}
            className={estilosBotonAprobar}
          >
            Aprobar (examen final)
          </button>
        )}

        {(materia.estado === 'cursando' || materia.estado === 'regular') && (
          <button
            type="button"
            disabled={procesando}
            onClick={() => cambiarEstado('libre')}
            className={estilosBotonSecundario}
          >
            Marcar libre
          </button>
        )}

        {materia.estado !== 'disponible' && (
          <button
            type="button"
            disabled={procesando}
            onClick={corregir}
            className={estilosBotonCorregir}
          >
            Corregir registro
          </button>
        )}
      </div>
      {error && <p className="mt-2 text-xs text-[#d03b3b] dark:text-[#f87171]">{error}</p>}
    </div>
  )
}

export default AccionesMateria
