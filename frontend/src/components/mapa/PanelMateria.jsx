// El panel que se abre al tocar una materia en Mi Carrera: estado, qué pide para cursar y para el final,
// qué materias habilita y los botones para cargarla (AccionesMateria.jsx).

import { ArrowRight, Check, Lock, Route, X } from 'lucide-react'
import { configDeEstado } from '../../lib/estados'
import { desbloqueaA, requisitosDe } from '../../lib/requisitos'
import AccionesMateria from './AccionesMateria'

// En la materia que pide todo el plan, listamos hasta 8 de las que faltan, no todas.
const MAXIMO_FALTANTES_LISTADOS = 8

function textoRequisito(requiere) {
  return requiere === 'aprobada' ? 'aprobada' : 'cursada'
}

// Arma el texto de lo que falta, por ejemplo "aprobar Programación I".
function textoFaltante(requisito) {
  return requisito.requiere === 'aprobada'
    ? `aprobar ${requisito.materia.nombre}`
    : `tener cursada ${requisito.materia.nombre}`
}

function PanelMateria({ indice, materia, enRutaCritica, onCerrar }) {
  const config = configDeEstado(materia.estado)
  const Icon = config.icon
  const requiereTodo = indice.requierenTodo.has(materia.materia_id)

  // Todo sale de lib/requisitos.js, con el grafo que ya trajo MiCarrera: no hacemos pedidos nuevos.
  const paraCursar = requisitosDe(indice, materia.materia_id, 'cursar')
  const paraAprobar = requisitosDe(indice, materia.materia_id, 'final')
  const habilita = desbloqueaA(indice, materia.materia_id)
  const faltanParaCursar = paraCursar.filter((requisito) => !requisito.cumple)

  return (
    <aside className="rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
      <div className="flex items-start justify-between gap-2">
        <div>
          <h2 className="text-base font-semibold leading-tight text-slate-900 dark:text-slate-100">{materia.nombre}</h2>
          <p className="text-xs text-slate-400 dark:text-slate-500">
            {materia.codigo} · {materia.anio_carrera}° año
          </p>
        </div>
        <button
          type="button"
          onClick={onCerrar}
          aria-label="Cerrar"
          className="rounded-md p-1 text-slate-400 dark:text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-600 dark:hover:text-slate-300"
        >
          <X size={16} aria-hidden="true" />
        </button>
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-2">
        <span
          className={`inline-flex items-center gap-1.5 rounded-full px-2 py-1 text-xs font-medium ${config.bg} ${config.text}`}
        >
          <Icon size={13} aria-hidden="true" />
          {config.label}
          {materia.estado === 'aprobada' && materia.nota != null && ` · nota ${materia.nota}`}
        </span>
        {enRutaCritica && (
          <span className="inline-flex items-center gap-1.5 rounded-full bg-[#ea6c1f]/10 px-2 py-1 text-xs font-medium text-[#ea6c1f] dark:text-[#fb923c]">
            <Route size={13} aria-hidden="true" />
            En la ruta crítica
          </span>
        )}
        {materia.simulado && (
          <span className="inline-flex items-center gap-1.5 rounded-full bg-[#7c5fe0]/10 px-2 py-1 text-xs font-medium text-[#7c5fe0] dark:text-[#a78bfa]">
            Simulada
          </span>
        )}
      </div>

      {/* Si está bloqueada, le decimos en una frase qué le falta para poder cursarla. */}
      {materia.estado === 'bloqueada' && faltanParaCursar.length > 0 && (
        <p className="mt-3 rounded-md bg-slate-50 dark:bg-slate-800 p-2.5 text-xs leading-relaxed text-slate-600 dark:text-slate-400">
          Aún no está en condiciones de cursar esta materia. Le falta {faltanParaCursar.map(textoFaltante).join(', y ')}.
        </p>
      )}

      {requiereTodo ? (
        <RequisitoTodoElPlan requisitos={paraAprobar} />
      ) : (
        <>
          <ListaRequisitos titulo="Requisitos para cursar" requisitos={paraCursar} />
          <ListaRequisitos titulo="Requisitos para aprobar" requisitos={paraAprobar} />
        </>
      )}

      {habilita.length > 0 && (
        <div className="mt-4">
          <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-400 dark:text-slate-500">
            Materias que habilita
          </h3>
          <ul className="mt-1.5 space-y-1">
            {habilita.map((destino) => (
              <li
                key={destino.materia_id}
                className="flex items-center gap-1.5 text-xs text-slate-600 dark:text-slate-400"
              >
                <ArrowRight size={12} className="shrink-0 text-slate-400 dark:text-slate-500" aria-hidden="true" />
                {destino.nombre}
              </li>
            ))}
          </ul>
        </div>
      )}

      {materia.estado !== 'bloqueada' && (
        <div className="mt-4 border-t border-slate-100 dark:border-slate-800 pt-3">
          <AccionesMateria materia={materia} />
        </div>
      )}
    </aside>
  )
}

// Una lista de requisitos con tilde (cumple) o candado (falta).
function ListaRequisitos({ titulo, requisitos }) {
  if (requisitos.length === 0) return null

  return (
    <div className="mt-4">
      <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-400 dark:text-slate-500">{titulo}</h3>
      <ul className="mt-1.5 space-y-1">
        {requisitos.map((requisito) => (
          <li
            key={`${requisito.materia.materia_id}-${requisito.requiere}`}
            className="flex items-start gap-1.5 text-xs"
          >
            {requisito.cumple ? (
              <Check size={13} className="mt-0.5 shrink-0 text-[#0ca30c] dark:text-[#4ade80]" aria-hidden="true" />
            ) : (
              <Lock size={13} className="mt-0.5 shrink-0 text-slate-400 dark:text-slate-500" aria-hidden="true" />
            )}
            <span className={requisito.cumple ? 'text-slate-500 dark:text-slate-400' : 'text-slate-700 dark:text-slate-300'}>
              {requisito.materia.nombre}{' '}
              <span className="text-slate-400 dark:text-slate-500">({textoRequisito(requisito.requiere)})</span>
            </span>
          </li>
        ))}
      </ul>
    </div>
  )
}

// La versión corta para la materia que pide todo el plan aprobado.
function RequisitoTodoElPlan({ requisitos }) {
  const faltantes = requisitos.filter((requisito) => !requisito.cumple)
  const listadas = faltantes.slice(0, MAXIMO_FALTANTES_LISTADOS)
  const restantes = faltantes.length - listadas.length

  return (
    <div className="mt-4">
      <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-400 dark:text-slate-500">
        Requisitos para aprobar
      </h3>
      <p className="mt-1.5 text-xs leading-relaxed text-slate-600 dark:text-slate-400">
        Tener aprobadas las {requisitos.length} materias del plan.{' '}
        {faltantes.length === 0 ? (
          <span className="font-medium text-[#0ca30c] dark:text-[#4ade80]">Cumple con todas.</span>
        ) : (
          <span className="font-medium text-slate-900 dark:text-slate-100">Le faltan {faltantes.length}.</span>
        )}
      </p>
      {faltantes.length > 0 && (
        <ul className="mt-1.5 space-y-1">
          {listadas.map((requisito) => (
            <li
              key={requisito.materia.materia_id}
              className="flex items-start gap-1.5 text-xs text-slate-700 dark:text-slate-300"
            >
              <Lock size={13} className="mt-0.5 shrink-0 text-slate-400 dark:text-slate-500" aria-hidden="true" />
              {requisito.materia.nombre}
            </li>
          ))}
          {restantes > 0 && (
            <li className="pl-[18px] text-xs text-slate-400 dark:text-slate-500">y {restantes} más</li>
          )}
        </ul>
      )}
    </div>
  )
}

export default PanelMateria
