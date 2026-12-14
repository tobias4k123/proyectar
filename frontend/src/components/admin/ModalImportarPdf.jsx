// Importar una carrera desde un PDF con nuestro formato (el que baja "Descargar PDF").
// Va en dos pasos: al elegir el archivo pedimos la vista previa, que no guarda nada; recién al
// confirmar hacemos la importación. El PDF lo lee importar_pdf.py en el backend.

import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { AlertTriangle, CheckCircle2, FileUp, X, XCircle } from 'lucide-react'
import * as api from '../../lib/apiClient'
import { useAuthStore } from '../../store/useAuthStore'

const BOTON_PRIMARIO =
  'rounded-md bg-slate-900 dark:bg-slate-100 px-3 py-2 text-sm font-medium text-white dark:text-slate-900 hover:bg-slate-800 dark:hover:bg-white disabled:cursor-not-allowed disabled:opacity-60'
const BOTON_SECUNDARIO =
  'rounded-md border border-slate-300 dark:border-slate-700 px-3 py-2 text-sm font-medium text-slate-700 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800'

function ModalImportarPdf({ onCerrar, onImportada }) {
  const token = useAuthStore((state) => state.token)
  const [archivo, setArchivo] = useState(null)

  // Los dos pedidos (apiClient.js): vista previa e importación.
  const vistaPrevia = useMutation({
    mutationFn: (elegido) => api.vistaPreviaImportacion(token, elegido),
  })
  const importacion = useMutation({
    mutationFn: () => api.importarCarrera(token, archivo),
    onSuccess: onImportada,
  })

  // Al elegir un archivo pedimos la vista previa enseguida. Vaciamos el campo para poder volver a elegir
  // el mismo archivo si lo corregimos.
  function elegirArchivo(event) {
    const elegido = event.target.files?.[0]
    event.target.value = ''
    if (!elegido) return
    setArchivo(elegido)
    importacion.reset()
    vistaPrevia.mutate(elegido)
  }

  const datos = vistaPrevia.data

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 dark:bg-slate-950/70 p-4">
      <div className="flex max-h-[90svh] w-full max-w-2xl flex-col rounded-lg bg-white dark:bg-slate-900 shadow-lg">
        <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 px-6 py-4">
          <h2 className="text-lg font-semibold text-slate-900 dark:text-slate-100">Importar carrera desde PDF</h2>
          <button
            type="button"
            onClick={onCerrar}
            aria-label="Cerrar"
            className="text-slate-400 dark:text-slate-500 hover:text-slate-600 dark:hover:text-slate-300"
          >
            <X size={18} aria-hidden="true" />
          </button>
        </div>

        <div className="space-y-4 overflow-y-auto px-6 py-4">
          <p className="text-sm text-slate-600 dark:text-slate-400">
            El PDF tiene que tener el formato de ProyectAR: el que se obtiene con «Descargar PDF».
            Nada se guarda hasta que confirmes.
          </p>

          <label className="flex cursor-pointer items-center justify-center gap-2 rounded-lg border-2 border-dashed border-slate-300 dark:border-slate-700 px-4 py-6 text-sm font-medium text-slate-700 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800">
            <FileUp size={18} aria-hidden="true" />
            {archivo ? `Elegir otro archivo (ahora: ${archivo.name})` : 'Elegir el PDF del plan'}
            <input
              type="file"
              accept="application/pdf,.pdf"
              onChange={elegirArchivo}
              className="sr-only"
              data-importar-pdf
            />
          </label>

          {vistaPrevia.isPending && (
            <p className="text-sm text-slate-500 dark:text-slate-400">Leyendo el PDF…</p>
          )}

          {vistaPrevia.isError && (
            <p className="text-sm text-[#d03b3b] dark:text-[#f87171]">{vistaPrevia.error.message}</p>
          )}

          {/* Lo que encontró en el PDF. El botón Importar solo se habilita si no hay errores (se_puede_importar). */}
          {datos && <Resumen datos={datos} />}

          {importacion.isError && (
            <p className="text-sm text-[#d03b3b] dark:text-[#f87171]">{importacion.error.message}</p>
          )}
        </div>

        <div className="flex justify-end gap-2 border-t border-slate-200 dark:border-slate-800 px-6 py-4">
          <button type="button" onClick={onCerrar} className={BOTON_SECUNDARIO}>
            Cancelar
          </button>
          <button
            type="button"
            onClick={() => importacion.mutate()}
            disabled={!datos?.se_puede_importar || importacion.isPending || vistaPrevia.isPending}
            className={BOTON_PRIMARIO}
          >
            {importacion.isPending ? 'Importando…' : 'Importar carrera'}
          </button>
        </div>
      </div>
    </div>
  )
}

// El resumen de la vista previa: carrera, cantidades, errores, advertencias y las materias por año.
function Resumen({ datos }) {
  const anios = [...new Set(datos.materias.map((m) => m.anio_carrera))].sort((a, b) => a - b)

  return (
    <div className="space-y-4" data-vista-previa>
      <div className="rounded-lg border border-slate-200 dark:border-slate-800 p-4">
        <p className="font-semibold text-slate-900 dark:text-slate-100">{datos.nombre || 'Sin nombre'}</p>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          {datos.plan ?? 'Sin número de plan'} · correlatividades{' '}
          {datos.correlatividades_oficiales ? 'oficiales' : 'de ejemplo'}
        </p>
        <p className="mt-2 text-sm text-slate-700 dark:text-slate-300">
          {datos.materias.length} materias en {anios.length} años · {datos.cantidad_correlatividades}{' '}
          correlatividades
        </p>
      </div>

      {datos.errores.length > 0 ? (
        <Problemas
          titulo={`No se puede importar: ${datos.errores.length} ${datos.errores.length === 1 ? 'error' : 'errores'}`}
          lista={datos.errores}
          Icon={XCircle}
          clases="border-[#d03b3b]/30 bg-[#d03b3b]/5 text-[#b42323] dark:text-[#f87171]"
        />
      ) : (
        <p className="flex items-center gap-2 text-sm font-medium text-[#0a8a0a] dark:text-[#4ade80]">
          <CheckCircle2 size={16} aria-hidden="true" />
          El plan es válido y no tiene ciclos. Revíselo y confirme.
        </p>
      )}

      {datos.advertencias.length > 0 && (
        <Problemas
          titulo="Para revisar (no impide importar)"
          lista={datos.advertencias}
          Icon={AlertTriangle}
          clases="border-amber-300/60 bg-amber-50 text-amber-900 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-200"
        />
      )}

      <div className="grid gap-3 sm:grid-cols-2">
        {anios.map((anio) => (
          <div key={anio} className="rounded-lg border border-slate-200 dark:border-slate-800 p-3">
            <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              {anio}° año
            </p>
            <ul className="space-y-0.5 text-sm text-slate-700 dark:text-slate-300">
              {datos.materias
                .filter((m) => m.anio_carrera === anio)
                .map((m) => (
                  <li key={m.codigo}>
                    <span className="text-xs text-slate-400 dark:text-slate-500">{m.codigo}</span> {m.nombre}
                  </li>
                ))}
            </ul>
          </div>
        ))}
      </div>
    </div>
  )
}

// Una caja con la lista de errores o de advertencias, cada una con su fila del PDF.
function Problemas({ titulo, lista, Icon, clases }) {
  return (
    <div className={`rounded-lg border p-3 text-sm ${clases}`}>
      <p className="mb-1 flex items-center gap-2 font-semibold">
        <Icon size={16} aria-hidden="true" />
        {titulo}
      </p>
      <ul className="list-disc space-y-0.5 pl-6">
        {lista.map((problema, i) => (
          <li key={i}>
            {problema.fila ? `Fila ${problema.fila}: ` : ''}
            {problema.mensaje}
          </li>
        ))}
      </ul>
    </div>
  )
}

export default ModalImportarPdf
