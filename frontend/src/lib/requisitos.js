// Cuentas sobre el grafo que hacemos en el navegador, con lo que ya trajo la API: qué pide cada materia
// y qué habilita. Lo usan PanelMateria.jsx, MiCarrera.jsx y lib/mapaMaterias.js.

// Si una materia pide al 60 % o más del plan (la Práctica Profesionalizante II), no le dibujamos
// las flechas: serían decenas. En su lugar mostramos "Requiere todo el plan aprobado".
export const UMBRAL_REQUIERE_TODO = 0.6

// ¿La correlativa cumple? "aprobada" pide aprobada; "cursada" acepta regular o aprobada. Es la misma regla que grafo.py.
export function cumpleRequisito(estadoCorrelativa, requiere) {
  if (requiere === 'aprobada') return estadoCorrelativa === 'aprobada'
  return estadoCorrelativa === 'aprobada' || estadoCorrelativa === 'regular'
}

// Ordenamos el grafo que mandó la API para buscar rápido: las materias por id y, para cada una,
// las flechas que le llegan (entrantes) y las que salen (salientes). Lo arma MiCarrera una sola vez.
export function indexarGrafo({ nodos = [], aristas = [] }) {
  const porId = new Map(nodos.map((materia) => [materia.materia_id, materia]))
  const entrantes = new Map()
  const salientes = new Map()

  for (const arista of aristas) {
    if (!porId.has(arista.origen_id) || !porId.has(arista.destino_id)) continue
    if (!entrantes.has(arista.destino_id)) entrantes.set(arista.destino_id, [])
    if (!salientes.has(arista.origen_id)) salientes.set(arista.origen_id, [])
    entrantes.get(arista.destino_id).push(arista)
    salientes.get(arista.origen_id).push(arista)
  }

  // Acá marcamos las materias que piden casi todo el plan (ver UMBRAL_REQUIERE_TODO).
  const requierenTodo = new Set()
  const minimo = UMBRAL_REQUIERE_TODO * Math.max(nodos.length - 1, 1)
  for (const [materiaId, lista] of entrantes) {
    const correlativasDistintas = new Set(lista.map((a) => a.origen_id))
    if (correlativasDistintas.size >= minimo) requierenTodo.add(materiaId)
  }

  return { nodos, aristas, porId, entrantes, salientes, requierenTodo }
}

// Lo que pide una materia para cursar o para el final, y si cada requisito ya se cumple. Lo muestra PanelMateria.
export function requisitosDe(indice, materiaId, tipo) {
  return (indice.entrantes.get(materiaId) ?? [])
    .filter((arista) => arista.tipo === tipo)
    .map((arista) => {
      const correlativa = indice.porId.get(arista.origen_id)
      return {
        materia: correlativa,
        requiere: arista.requiere,
        cumple: cumpleRequisito(correlativa.estado, arista.requiere),
      }
    })
    .sort((a, b) => a.materia.nombre.localeCompare(b.materia.nombre))
}

// Todas las materias que dependen de esta, directa o indirectamente. La usa la simulación de MiCarrera:
// si destildamos una materia simulada, también se caen las que dependían de ella.
export function descendientesDe(indice, materiaId) {
  const alcanzadas = new Set()
  const pendientes = [materiaId]
  while (pendientes.length > 0) {
    const actual = pendientes.pop()
    for (const arista of indice.salientes.get(actual) ?? []) {
      if (alcanzadas.has(arista.destino_id)) continue
      alcanzadas.add(arista.destino_id)
      pendientes.push(arista.destino_id)
    }
  }
  return alcanzadas
}

// Las materias que habilita directamente (sin repetir). Es la lista "Materias que habilita" del panel.
export function desbloqueaA(indice, materiaId) {
  const vistas = new Set()
  return (indice.salientes.get(materiaId) ?? [])
    .filter((arista) => !indice.requierenTodo.has(arista.destino_id))
    .filter((arista) => {
      if (vistas.has(arista.destino_id)) return false
      vistas.add(arista.destino_id)
      return true
    })
    .map((arista) => indice.porId.get(arista.destino_id))
    .sort((a, b) => a.nombre.localeCompare(b.nombre))
}
