import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { FileDown, FileUp, Pencil, Plus, Trash2 } from 'lucide-react'
import * as api from '../lib/apiClient'
import { useAuthStore } from '../store/useAuthStore'
import { useUsuarioActual } from '../lib/useUsuarioActual'
import TabMaterias from '../components/admin/TabMaterias'
import TabCorrelatividades from '../components/admin/TabCorrelatividades'
import ModalCarrera from '../components/admin/ModalCarrera'
import ModalImportarPdf from '../components/admin/ModalImportarPdf'

const TABS = [
  { id: 'materias', label: 'Materias' },
  { id: 'correlatividades', label: 'Correlatividades' },
]

const BOTON_SECUNDARIO =
  'inline-flex items-center gap-1.5 rounded-md border border-slate-300 dark:border-slate-700 px-3 py-2 text-sm font-medium text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-60'
const BOTON_PELIGRO =
  'inline-flex items-center gap-1.5 rounded-md border border-[#d03b3b]/40 px-3 py-2 text-sm font-medium text-[#d03b3b] dark:text-[#f87171] hover:bg-[#d03b3b]/5 disabled:cursor-not-allowed disabled:opacity-60'

function Admin() {
  const token = useAuthStore((state) => state.token)
  const queryClient = useQueryClient()
  const usuario = useUsuarioActual()
  const [tab, setTab] = useState('materias')
  const [eleccion, setEleccion] = useState(null)
  const [modalCarrera, setModalCarrera] = useState(null) // null | 'crear' | carrera a editar
  const [importando, setImportando] = useState(false)
  const [errorCarrera, setErrorCarrera] = useState(null)

  const carrerasQuery = useQuery({ queryKey: ['carreras'], queryFn: api.listarCarreras })
  const carreras = carrerasQuery.data ?? []

  // Se administra una carrera a la vez. Mientras no se elija otra, se
  // muestra la del propio administrador (o la primera de la lista).
  const carreraId = eleccion ?? usuario.data?.carrera?.id ?? carreras[0]?.id ?? null
  const carrera = carreras.find((c) => c.id === carreraId)

  // Las dos pestañas necesitan la lista de materias (la de
  // correlatividades para los selects de materia/correlativa) -- se pide
  // una sola vez acá y se comparte, en vez de duplicar el fetch.
  function actualizarTrasCambioDeCarreras() {
    queryClient.invalidateQueries({ queryKey: ['carreras'] })
    queryClient.invalidateQueries({ queryKey: ['admin'] })
  }

  const descarga = useMutation({
    mutationFn: () => api.descargarPlanPdf(token, carreraId),
    onSuccess: ({ blob, nombre }) => {
      // El PDF llega como Blob: se ofrece como descarga con un enlace
      // temporal, que se libera enseguida.
      const url = URL.createObjectURL(blob)
      const enlace = document.createElement('a')
      enlace.href = url
      enlace.download = nombre
      enlace.click()
      URL.revokeObjectURL(url)
    },
    onError: (err) => setErrorCarrera(err.message),
  })

  const eliminacion = useMutation({
    mutationFn: () => api.eliminarCarrera(token, carreraId),
    onSuccess: () => {
      setEleccion(null)
      setErrorCarrera(null)
      actualizarTrasCambioDeCarreras()
    },
    onError: (err) => setErrorCarrera(err.message),
  })

  function eliminar() {
    const confirmado = window.confirm(
      `¿Eliminar la carrera "${carrera.nombre}" con sus ${carrera.cantidad_materias} materias y ` +
        'todas sus correlatividades? Esta acción no se puede deshacer.',
    )
    if (!confirmado) return
    setErrorCarrera(null)
    eliminacion.mutate()
  }

  const materiasQuery = useQuery({
    queryKey: ['admin', 'materias', carreraId],
    queryFn: () => api.listarMateriasAdmin(token, carreraId),
    enabled: Boolean(token && carreraId),
  })

  return (
    <section className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900 dark:text-slate-100">Administración</h1>
        <p className="text-slate-600 dark:text-slate-400">
          Gestioná las carreras y, de cada una, las materias y correlatividades de su plan de estudios.
        </p>
      </div>

      <div className="flex flex-wrap items-end gap-3 rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
        <label className="flex min-w-0 flex-1 flex-col gap-1 text-sm font-medium text-slate-700 dark:text-slate-300">
          Carrera
          <select
            value={carreraId ?? ''}
            onChange={(event) => setEleccion(Number(event.target.value))}
            className="w-full rounded-md border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 px-3 py-2 text-sm font-normal focus:border-slate-500 focus:outline-none"
          >
            {carreras.map((opcion) => (
              <option key={opcion.id} value={opcion.id}>
                {opcion.nombre} ({opcion.cantidad_materias} materias)
              </option>
            ))}
          </select>
        </label>
        <div className="flex flex-wrap gap-2">
          {carrera && (
            <button type="button" onClick={() => setModalCarrera(carrera)} className={BOTON_SECUNDARIO}>
              <Pencil size={15} aria-hidden="true" />
              Editar carrera
            </button>
          )}
          <button type="button" onClick={() => setModalCarrera('crear')} className={BOTON_SECUNDARIO}>
            <Plus size={15} aria-hidden="true" />
            Nueva carrera
          </button>
        </div>
        <div className="flex w-full flex-wrap gap-2">
          <button type="button" onClick={() => setImportando(true)} className={BOTON_SECUNDARIO}>
            <FileUp size={15} aria-hidden="true" />
            Importar desde PDF
          </button>
          {carrera && (
            <>
              <button
                type="button"
                onClick={() => descarga.mutate()}
                disabled={descarga.isPending}
                className={BOTON_SECUNDARIO}
              >
                <FileDown size={15} aria-hidden="true" />
                {descarga.isPending ? 'Generando…' : 'Descargar PDF'}
              </button>
              <button
                type="button"
                onClick={eliminar}
                disabled={eliminacion.isPending}
                className={`${BOTON_PELIGRO} sm:ml-auto`}
              >
                <Trash2 size={15} aria-hidden="true" />
                Eliminar carrera
              </button>
            </>
          )}
        </div>
        {errorCarrera && (
          <p className="w-full text-sm text-[#d03b3b] dark:text-[#f87171]">{errorCarrera}</p>
        )}
        {carrera && !carrera.correlatividades_oficiales && (
          <p className="w-full text-xs text-amber-700 dark:text-amber-300">
            Esta carrera tiene correlatividades de ejemplo. Cuando cargues las oficiales, marcala
            como oficial desde «Editar carrera» para que los alumnos dejen de ver el aviso.
          </p>
        )}
      </div>

      <div className="flex gap-1 border-b border-slate-200 dark:border-slate-800">
        {TABS.map((item) => (
          <button
            key={item.id}
            type="button"
            onClick={() => setTab(item.id)}
            className={`px-4 py-2 text-sm font-medium transition-colors ${
              tab === item.id
                ? 'border-b-2 border-slate-900 text-slate-900 dark:text-slate-100'
                : 'text-slate-500 dark:text-slate-400 hover:text-slate-700'
            }`}
          >
            {item.label}
          </button>
        ))}
      </div>

      {carreraId &&
        (tab === 'materias' ? (
          <TabMaterias materiasQuery={materiasQuery} carreraId={carreraId} />
        ) : (
          <TabCorrelatividades materiasQuery={materiasQuery} carreraId={carreraId} />
        ))}

      {importando && (
        <ModalImportarPdf
          onCerrar={() => setImportando(false)}
          onImportada={(nueva) => {
            setImportando(false)
            setEleccion(nueva.id)
            setErrorCarrera(null)
            actualizarTrasCambioDeCarreras()
          }}
        />
      )}

      {modalCarrera && (
        <ModalCarrera
          carrera={modalCarrera === 'crear' ? null : modalCarrera}
          onCerrar={() => setModalCarrera(null)}
          onGuardado={(guardada) => {
            setModalCarrera(null)
            setEleccion(guardada.id)
            queryClient.invalidateQueries({ queryKey: ['carreras'] })
            // el aviso de "correlatividades de ejemplo" depende de esto
            queryClient.invalidateQueries({ queryKey: ['usuario-actual'] })
          }}
        />
      )}
    </section>
  )
}

export default Admin
