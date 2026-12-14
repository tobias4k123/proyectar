// La vista en lista de Mi Carrera, pensada para el celular: las materias agrupadas por año, con su estado
// y los botones para cargarlas (AccionesMateria) en la misma fila.

import { Route } from 'lucide-react'
import { configDeEstado } from '../../lib/estados'
import AccionesMateria from './AccionesMateria'

const COLUMNAS = 'sm:grid-cols-[minmax(0,2fr)_minmax(0,1fr)_minmax(0,2fr)]'

function ListaMaterias({ indice, rutaCriticaIds = [], onSeleccionar }) {
  const enRutaCritica = new Set(rutaCriticaIds)

  // Agrupamos las materias por año.
  const porAnio = new Map()
  for (const materia of indice.nodos) {
    if (!porAnio.has(materia.anio_carrera)) porAnio.set(materia.anio_carrera, [])
    porAnio.get(materia.anio_carrera).push(materia)
  }
  const anios = [...porAnio.keys()].sort((a, b) => a - b)

  return (
    <div className="space-y-4">
      {anios.map((anio) => (
        <section
          key={anio}
          className="overflow-hidden rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900"
        >
          <h2 className="border-b border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800 px-4 py-2 text-sm font-semibold text-slate-700 dark:text-slate-300">
            {anio}° año
          </h2>
          <ul className="divide-y divide-slate-100 dark:divide-slate-800">
            {porAnio.get(anio).map((materia) => {
              const config = configDeEstado(materia.estado)
              const Icon = config.icon
              return (
                <li
                  key={materia.materia_id}
                  data-lista-materia={materia.materia_id}
                  className={`grid grid-cols-1 gap-1 px-4 py-3 sm:items-start sm:gap-4 ${COLUMNAS}`}
                >
                  <div>
                    <button
                      type="button"
                      onClick={() => onSeleccionar(materia.materia_id)}
                      className="inline-flex min-h-10 items-center text-left text-sm font-medium text-slate-900 dark:text-slate-100 hover:underline sm:min-h-0"
                    >
                      {materia.nombre}
                    </button>
                    <p className="text-xs text-slate-400 dark:text-slate-500">{materia.codigo}</p>
                  </div>

                  <div className="flex flex-wrap items-center gap-x-3 gap-y-1 sm:block">
                    <span
                      className={`inline-flex items-center gap-1.5 rounded-full px-2 py-1 text-xs font-medium ${config.bg} ${config.text}`}
                    >
                      <Icon size={13} aria-hidden="true" />
                      {config.label}
                    </span>
                    {materia.estado === 'aprobada' && materia.nota != null && (
                      <p className="text-xs text-slate-500 dark:text-slate-400 sm:mt-1">Nota: {materia.nota}</p>
                    )}
                    {enRutaCritica.has(materia.materia_id) && (
                      <p className="flex items-center gap-1 text-xs text-[#ea6c1f] dark:text-[#fb923c] sm:mt-1">
                        <Route size={11} aria-hidden="true" />
                        Ruta crítica
                      </p>
                    )}
                  </div>

                  <div>
                    {/* Si está bloqueada no hay nada para cargar; si no, los mismos botones que en el panel. */}
                    {materia.estado === 'bloqueada' ? (
                      <span className="text-xs text-slate-400 dark:text-slate-500">
                        No cumple las correlatividades requeridas
                      </span>
                    ) : (
                      <AccionesMateria materia={materia} />
                    )}
                  </div>
                </li>
              )
            })}
          </ul>
        </section>
      ))}
    </div>
  )
}

export default ListaMaterias
