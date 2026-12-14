// El mapa de correlatividades de Mi Carrera: las tarjetas de las materias y las flechas entre ellas.
// Las posiciones las calcula lib/mapaMaterias.js; acá solo las dibujamos y decidimos los colores.

import { useEffect, useMemo, useRef, useState } from 'react'
import { construirMapa } from '../../lib/mapaMaterias'
import TarjetaMateria from './TarjetaMateria'

// Los colores de las flechas. Los dos primeros son variables de CSS (index.css) porque cambian con el modo oscuro.
const COLOR_LINEA = 'var(--linea-mapa)'
const COLOR_LINEA_ACTIVA = 'var(--linea-mapa-activa)'
const COLOR_RUTA_CRITICA = '#ea6c1f'
const COLOR_SIMULADO = '#7c5fe0'

// Mide el ancho disponible y el tamaño de letra, y vuelve a medir si cambia el tamaño de la ventana
// (ResizeObserver). Con eso construirMapa acomoda el mapa a la pantalla.
function useMedidasDelMapa() {
  const contenedorRef = useRef(null)
  const [medidas, setMedidas] = useState({ pxPorRem: 16, ancho: 0 })

  useEffect(() => {
    const nodo = contenedorRef.current
    if (!nodo) return undefined
    const actualizar = (ancho) =>
      setMedidas({
        pxPorRem: parseFloat(getComputedStyle(document.documentElement).fontSize) || 16,
        ancho,
      })
    const observador = new ResizeObserver(([entrada]) => actualizar(entrada.contentRect.width))
    observador.observe(nodo)
    actualizar(nodo.clientWidth)
    return () => observador.disconnect()
  }, [])

  return [contenedorRef, medidas]
}

function MapaMaterias({
  indice,
  seleccionId,
  rutaCriticaIds = [],
  simuladasIds = [],
  modoSimulacion = false,
  onSeleccionar,
}) {
  const [contenedorRef, { pxPorRem, ancho: anchoDisponible }] = useMedidasDelMapa()

  // Recalculamos el mapa solo si cambia el grafo o las medidas.
  const mapa = useMemo(
    () => construirMapa(indice, pxPorRem, anchoDisponible),
    [indice, pxPorRem, anchoDisponible],
  )

  const enRutaCritica = useMemo(() => new Set(rutaCriticaIds), [rutaCriticaIds])
  const simuladas = useMemo(() => new Set(simuladasIds), [simuladasIds])

  // Los tramos de la ruta crítica, como pares "origen-destino", para pintar esas flechas de naranja.
  const tramosCriticos = useMemo(() => {
    const tramos = new Set()
    for (let i = 0; i < rutaCriticaIds.length - 1; i++) {
      tramos.add(`${rutaCriticaIds[i]}-${rutaCriticaIds[i + 1]}`)
    }
    return tramos
  }, [rutaCriticaIds])

  // Al elegir una materia, nos quedamos con ella y sus vecinas directas; el resto se ve más apagado.
  const relacionadas = useMemo(() => {
    if (!seleccionId) return null
    const ids = new Set([seleccionId])
    for (const conexion of mapa.conexiones) {
      if (conexion.origenId === seleccionId) ids.add(conexion.destinoId)
      if (conexion.destinoId === seleccionId) ids.add(conexion.origenId)
    }
    return ids
  }, [mapa.conexiones, seleccionId])

  return (
    <div
      ref={contenedorRef}
      className="overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-2"
    >
      <div className="relative mx-auto" style={{ width: mapa.ancho, height: mapa.alto }}>
        <svg
          data-mapa="correlatividades"
          className="pointer-events-none absolute inset-0"
          width={mapa.ancho}
          height={mapa.alto}
          aria-hidden="true"
        >
          {/* Las puntas de flecha, una por color. */}
          <defs>
            {[
              ['punta-linea', COLOR_LINEA],
              ['punta-linea-activa', COLOR_LINEA_ACTIVA],
              ['punta-linea-critica', COLOR_RUTA_CRITICA],
              ['punta-linea-simulada', COLOR_SIMULADO],
            ].map(([id, color]) => (
              <marker
                key={id}
                id={id}
                viewBox="0 0 10 10"
                refX="9"
                refY="5"
                markerWidth="5"
                markerHeight="5"
                orient="auto-start-reverse"
              >
                <path d="M 0 0 L 10 5 L 0 10 z" fill={color} />
              </marker>
            ))}
          </defs>

          {mapa.conexiones.map((conexion) => {
            const activa =
              seleccionId !== null &&
              (conexion.origenId === seleccionId || conexion.destinoId === seleccionId)
            const desdeSimulada = simuladas.has(conexion.origenId)
            const critica = tramosCriticos.has(conexion.id)
            const apagada = seleccionId !== null && !activa

            // El color de cada flecha. Manda la selección, después la simulación (violeta) y después la ruta crítica (naranja).
            let color = COLOR_LINEA
            let marcador = 'punta-linea'
            if (activa) {
              color = COLOR_LINEA_ACTIVA
              marcador = 'punta-linea-activa'
            } else if (desdeSimulada) {
              color = COLOR_SIMULADO
              marcador = 'punta-linea-simulada'
            } else if (critica) {
              color = COLOR_RUTA_CRITICA
              marcador = 'punta-linea-critica'
            }

            return (
              <path
                key={conexion.id}
                d={conexion.d}
                fill="none"
                stroke={color}
                strokeWidth={activa || critica || desdeSimulada ? 2.5 : 1.5}
                opacity={apagada ? 0.35 : 1}
                markerEnd={`url(#${marcador})`}
              />
            )
          })}
        </svg>

        {mapa.columnas.map((columna) => (
          <p
            key={columna.anio}
            style={{ left: columna.x, width: mapa.anchoTarjeta }}
            className="absolute top-0 text-center text-xs font-semibold uppercase tracking-wide text-slate-400 dark:text-slate-500"
          >
            {columna.anio}° año
          </p>
        ))}

        {/* Las tarjetas van encima del SVG, cada una en su posición. En la simulación se deshabilitan las bloqueadas
           y las aprobadas de verdad. */}
        {mapa.materias.map(({ materia, x, y }) => (
          <TarjetaMateria
            key={materia.materia_id}
            materia={materia}
            x={x}
            y={y}
            ancho={mapa.anchoTarjeta}
            seleccionada={seleccionId === materia.materia_id}
            atenuada={Boolean(relacionadas) && !relacionadas.has(materia.materia_id)}
            requiereTodo={indice.requierenTodo.has(materia.materia_id)}
            enRutaCritica={enRutaCritica.has(materia.materia_id)}
            deshabilitada={
              modoSimulacion &&
              (materia.estado === 'bloqueada' ||
                (materia.estado === 'aprobada' && !materia.simulado))
            }
            onSeleccionar={onSeleccionar}
          />
        ))}
      </div>
    </div>
  )
}

export default MapaMaterias
