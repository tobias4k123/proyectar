// Calcula dónde va cada tarjeta y cada flecha del mapa. No dibuja nada: devuelve posiciones y trazos
// que después pinta components/mapa/MapaMaterias.jsx. Una columna por año y una fila por materia.

// Las medidas en rem (1 rem = el tamaño de letra, normalmente 16 px). Así el mapa crece si el usuario agranda la letra.
export const ANCHO_TARJETA_REM = 14
export const ALTO_TARJETA_REM = 5.5
export const SEPARACION_X_REM = 5
export const SEPARACION_Y_REM = 1
export const MARGEN_REM = 1
export const ALTO_ENCABEZADO_REM = 2

// Límites para cuando sobra o falta espacio: cuánto se pueden separar o achicar las columnas y las tarjetas.
const FACTOR_SEPARACION_MAXIMA = 2.5

const SEPARACION_X_MINIMA_REM = 2
const ANCHO_TARJETA_MINIMO_REM = 12

const MARGEN_FLECHA_REM = 0.2

// Para ordenar materias por su código.
function porCodigo(porId) {
  return (a, b) => porId.get(a).codigo.localeCompare(porId.get(b).codigo)
}

// Ordena las materias de un año para que, si una es correlativa de otra del mismo año, quede arriba.
// Así las flechas dentro de una columna van siempre hacia abajo. Si no hay relación, van por código.
function ordenarAnio(ids, entrantesIntra, salientesIntra, porId) {
  const comparar = porCodigo(porId)
  const pendientes = new Set(ids)
  const emitidos = []
  const yaEmitida = new Set()

  const listaParaEmitir = (id) =>
    (entrantesIntra.get(id) ?? []).every((previa) => yaEmitida.has(previa))

  // Pone una materia en la lista y enseguida las del mismo año que dependen de ella, si ya pueden ir.
  function emitir(id) {
    if (yaEmitida.has(id)) return
    emitidos.push(id)
    yaEmitida.add(id)
    pendientes.delete(id)
    for (const siguiente of [...(salientesIntra.get(id) ?? [])].sort(comparar)) {
      if (!yaEmitida.has(siguiente) && listaParaEmitir(siguiente)) emitir(siguiente)
    }
  }

  while (pendientes.size > 0) {
    const ordenadas = [...pendientes].sort(comparar)
    emitir(ordenadas.find(listaParaEmitir) ?? ordenadas[0])
  }

  return emitidos
}

// El dibujo de una flecha (el atributo "d" de un <path> de SVG).
function trazado(origen, destino, medidas) {
  const { anchoTarjeta, altoTarjeta, separacionX, margenFlecha } = medidas
  const salidaDerechaX = origen.x + anchoTarjeta
  const centroOrigenY = origen.y + altoTarjeta / 2
  const centroDestinoY = destino.y + altoTarjeta / 2

  // Entre años distintos: una curva que sale por la derecha de la tarjeta y entra por la izquierda de la otra.
  if (origen.columna !== destino.columna) {
    const hasta = destino.x - margenFlecha
    const control = Math.max((hasta - salidaDerechaX) / 2, 20)
    return `M ${salidaDerechaX},${centroOrigenY} C ${salidaDerechaX + control},${centroOrigenY} ${
      hasta - control
    },${centroDestinoY} ${hasta},${centroDestinoY}`
  }

  const distanciaFilas = Math.abs(destino.fila - origen.fila)

  // En el mismo año y una debajo de la otra: una línea recta hacia abajo.
  if (distanciaFilas === 1 && destino.fila > origen.fila) {
    const centroX = origen.x + anchoTarjeta / 2
    return `M ${centroX},${origen.y + altoTarjeta} L ${centroX},${destino.y - margenFlecha}`
  }

  // En el mismo año pero más lejos: una curva por el costado derecho, para no pasar por encima de otras tarjetas.
  const desvio = Math.min(24 + distanciaFilas * 6, separacionX - 18)
  const hasta = salidaDerechaX + margenFlecha
  return `M ${salidaDerechaX},${centroOrigenY} C ${salidaDerechaX + desvio},${centroOrigenY} ${
    salidaDerechaX + desvio
  },${centroDestinoY} ${hasta},${centroDestinoY}`
}

// La función principal. La llama MapaMaterias cada vez que cambia el grafo o el ancho de la pantalla.
export function construirMapa(indice, pxPorRem = 16, anchoDisponible = 0) {
  const { nodos, aristas, porId, requierenTodo } = indice

  let anchoTarjeta = ANCHO_TARJETA_REM * pxPorRem
  const altoTarjeta = ALTO_TARJETA_REM * pxPorRem
  const separacionY = SEPARACION_Y_REM * pxPorRem
  const margen = MARGEN_REM * pxPorRem
  const altoEncabezado = ALTO_ENCABEZADO_REM * pxPorRem
  const separacionBase = SEPARACION_X_REM * pxPorRem

  const anios = [...new Set(nodos.map((m) => m.anio_carrera))].sort((a, b) => a - b)

  // Si las columnas no entran en el ancho disponible, achicamos las tarjetas (hasta un mínimo).
  if (anios.length > 1 && anchoDisponible > 0) {
    const entraCon =
      (anchoDisponible - 1 - margen * 2 - (anios.length - 1) * SEPARACION_X_MINIMA_REM * pxPorRem) /
      anios.length
    if (entraCon < anchoTarjeta) {
      anchoTarjeta = Math.max(entraCon, ANCHO_TARJETA_MINIMO_REM * pxPorRem)
    }
  }
  const idsPorAnio = new Map(anios.map((anio) => [anio, []]))
  for (const materia of nodos) idsPorAnio.get(materia.anio_carrera).push(materia.materia_id)

  // Si sobra espacio, separamos más las columnas (hasta un máximo); si falta, las juntamos.
  const anchoMinimo =
    margen * 2 + anios.length * anchoTarjeta + (anios.length - 1) * separacionBase
  const sobrante = anchoDisponible - anchoMinimo
  let separacionX = separacionBase
  if (anios.length > 1 && anchoDisponible > 0) {
    separacionX =
      sobrante >= 0
        ? Math.min(
            separacionBase + sobrante / (anios.length - 1),
            separacionBase * FACTOR_SEPARACION_MAXIMA,
          )
        : Math.max(
            separacionBase + sobrante / (anios.length - 1),
            SEPARACION_X_MINIMA_REM * pxPorRem,
          )
  }

  // La posición (x, y) de cada materia: columna según el año y fila según ordenarAnio.
  // Las flechas hacia la materia que pide todo el plan no cuentan (son demasiadas).
  const posiciones = new Map()
  anios.forEach((anio, columna) => {
    const idsDelAnio = idsPorAnio.get(anio)
    const delAnio = new Set(idsDelAnio)
    const entrantesIntra = new Map()
    const salientesIntra = new Map()
    for (const arista of aristas) {
      if (requierenTodo.has(arista.destino_id)) continue
      if (!delAnio.has(arista.origen_id) || !delAnio.has(arista.destino_id)) continue
      if (!entrantesIntra.has(arista.destino_id)) entrantesIntra.set(arista.destino_id, [])
      if (!salientesIntra.has(arista.origen_id)) salientesIntra.set(arista.origen_id, [])
      entrantesIntra.get(arista.destino_id).push(arista.origen_id)
      salientesIntra.get(arista.origen_id).push(arista.destino_id)
    }

    ordenarAnio(idsDelAnio, entrantesIntra, salientesIntra, porId).forEach((id, fila) => {
      posiciones.set(id, {
        columna,
        fila,
        x: margen + columna * (anchoTarjeta + separacionX),
        y: margen + altoEncabezado + fila * (altoTarjeta + separacionY),
      })
    })
  })

  // Una flecha por par de materias: si una correlatividad está para cursar y para el final, dibujamos una sola.
  const porPar = new Map()
  for (const arista of aristas) {
    if (requierenTodo.has(arista.destino_id)) continue
    if (!posiciones.has(arista.origen_id) || !posiciones.has(arista.destino_id)) continue
    const clave = `${arista.origen_id}-${arista.destino_id}`
    if (!porPar.has(clave)) {
      porPar.set(clave, { id: clave, origenId: arista.origen_id, destinoId: arista.destino_id })
    }
  }

  const medidas = {
    anchoTarjeta,
    altoTarjeta,
    separacionX,
    margenFlecha: MARGEN_FLECHA_REM * pxPorRem,
  }
  const conexiones = [...porPar.values()].map((conexion) => ({
    ...conexion,
    d: trazado(posiciones.get(conexion.origenId), posiciones.get(conexion.destinoId), medidas),
  }))

  const filasMaximas = Math.max(...anios.map((anio) => idsPorAnio.get(anio).length), 1)

  // Todo lo que necesita MapaMaterias para dibujar: encabezados de año, tarjetas, flechas y el tamaño total.
  return {
    columnas: anios.map((anio, columna) => ({
      anio,
      x: margen + columna * (anchoTarjeta + separacionX),
    })),
    materias: nodos
      .filter((materia) => posiciones.has(materia.materia_id))
      .map((materia) => ({ materia, ...posiciones.get(materia.materia_id) })),
    conexiones,
    anchoTarjeta,
    ancho: margen * 2 + anios.length * anchoTarjeta + (anios.length - 1) * separacionX,
    alto:
      margen * 2 + altoEncabezado + filasMaximas * altoTarjeta + (filasMaximas - 1) * separacionY,
  }
}
