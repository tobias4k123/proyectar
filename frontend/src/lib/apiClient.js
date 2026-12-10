// Cliente mínimo para hablar con el backend de ProyectAR (FastAPI).
// URL configurable por variable de entorno: en Docker la inyecta
// docker-compose (VITE_API_URL=http://localhost:8000); corriendo el
// frontend suelto con `npm run dev`, se toma de .env / .env.local.
import { useAuthStore } from '../store/useAuthStore'
import { queryClient } from './queryClient'

const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

async function manejarRespuesta(response) {
  if (!response.ok) {
    // 401 con una sesión activa = el token venció (dura 60 minutos). Se cierra
    // la sesión y ProtectedRoute manda al login. El 401 de un login fallido
    // no entra acá porque todavía no hay sesión iniciada.
    if (response.status === 401 && useAuthStore.getState().isAuthenticated) {
      useAuthStore.getState().logout()
      queryClient.clear()
    }
    let detalle = 'Ocurrió un error inesperado. Intente nuevamente.'
    try {
      const cuerpo = await response.json()
      if (cuerpo?.detail) detalle = cuerpo.detail
    } catch {
      // el cuerpo no era JSON válido; nos quedamos con el mensaje genérico
    }
    throw new Error(detalle)
  }
  // DELETE /alumnos/me/historial/{id} responde 204 sin cuerpo -- no hay
  // nada que parsear como JSON.
  if (response.status === 204) return null
  return response.json()
}

// POST /auth/login espera x-www-form-urlencoded (OAuth2PasswordRequestForm),
// con el email en el campo "username".
export async function login(email, password) {
  const body = new URLSearchParams()
  body.set('username', email)
  body.set('password', password)

  const response = await fetch(`${API_URL}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body,
  })
  return manejarRespuesta(response)
}

export async function registrar(nombre, email, password, carreraId) {
  const response = await fetch(`${API_URL}/auth/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ nombre, email, password, carrera_id: carreraId }),
  })
  return manejarRespuesta(response)
}

// Pública: el formulario de registro la usa antes de que exista la cuenta.
export async function listarCarreras() {
  const response = await fetch(`${API_URL}/carreras`)
  return manejarRespuesta(response)
}

// El historial de cada carrera se conserva: volver a una carrera anterior
// muestra todo como estaba.
export async function cambiarCarrera(token, carreraId) {
  const response = await fetch(`${API_URL}/alumnos/me/carrera`, {
    method: 'PUT',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ carrera_id: carreraId }),
  })
  return manejarRespuesta(response)
}

export async function obtenerUsuarioActual(token) {
  const response = await fetch(`${API_URL}/auth/me`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  return manejarRespuesta(response)
}

export async function obtenerGrafo(token) {
  const response = await fetch(`${API_URL}/grafo`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  return manejarRespuesta(response)
}

// GET /grafo/simulacion: mismo shape que /grafo (nodos + aristas) pero
// además trae `ruta_critica` (la cadena más larga de materias pendientes)
// y, si se pasan `materiasAprobadas`, calcula todo "como si" esas materias
// ya estuvieran aprobadas -- sin tocar el historial real del alumno.
export async function simularGrafo(token, materiasAprobadas = []) {
  const params = new URLSearchParams()
  for (const materiaId of materiasAprobadas) {
    params.append('materias_aprobadas', materiaId)
  }
  const response = await fetch(`${API_URL}/grafo/simulacion?${params.toString()}`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  return manejarRespuesta(response)
}

export async function obtenerDashboard(token) {
  const response = await fetch(`${API_URL}/alumnos/me/dashboard`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  return manejarRespuesta(response)
}

// Carga o corrige el estado de una materia en el historial del alumno.
// `nota` solo hace falta cuando `estado` es "aprobada" (1 a 10).
export async function actualizarHistorial(token, { materia_id, estado, nota }) {
  const response = await fetch(`${API_URL}/alumnos/me/historial`, {
    method: 'PUT',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ materia_id, estado, nota }),
  })
  return manejarRespuesta(response)
}

// Deshace la carga de una materia (vuelve a "sin cursar"), sin importar
// en qué estado esté -- es la forma de corregir un error de carga.
export async function eliminarHistorial(token, materiaId) {
  const response = await fetch(`${API_URL}/alumnos/me/historial/${materiaId}`, {
    method: 'DELETE',
    headers: { Authorization: `Bearer ${token}` },
  })
  return manejarRespuesta(response)
}

// ---------- Administración (CU-06/CU-07, requiere rol admin) ----------

export async function crearCarrera(token, { nombre, plan, correlatividades_oficiales }) {
  const response = await fetch(`${API_URL}/admin/carreras`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ nombre, plan, correlatividades_oficiales }),
  })
  return manejarRespuesta(response)
}

export async function actualizarCarrera(token, carreraId, { nombre, plan, correlatividades_oficiales }) {
  const response = await fetch(`${API_URL}/admin/carreras/${carreraId}`, {
    method: 'PUT',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ nombre, plan, correlatividades_oficiales }),
  })
  return manejarRespuesta(response)
}

export async function listarMateriasAdmin(token, carreraId) {
  const response = await fetch(`${API_URL}/admin/materias?carrera_id=${carreraId}`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  return manejarRespuesta(response)
}

export async function crearMateria(token, { carrera_id, codigo, nombre, anio_carrera }) {
  const response = await fetch(`${API_URL}/admin/materias`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ carrera_id, codigo, nombre, anio_carrera }),
  })
  return manejarRespuesta(response)
}

export async function actualizarMateria(token, materiaId, { codigo, nombre, anio_carrera }) {
  const response = await fetch(`${API_URL}/admin/materias/${materiaId}`, {
    method: 'PUT',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ codigo, nombre, anio_carrera }),
  })
  return manejarRespuesta(response)
}

export async function eliminarMateria(token, materiaId) {
  const response = await fetch(`${API_URL}/admin/materias/${materiaId}`, {
    method: 'DELETE',
    headers: { Authorization: `Bearer ${token}` },
  })
  return manejarRespuesta(response)
}

export async function listarCorrelatividadesAdmin(token, carreraId) {
  const response = await fetch(`${API_URL}/admin/correlatividades?carrera_id=${carreraId}`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  return manejarRespuesta(response)
}

export async function crearCorrelatividad(token, { materia_id, correlativa_id, tipo, requiere }) {
  const response = await fetch(`${API_URL}/admin/correlatividades`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ materia_id, correlativa_id, tipo, requiere }),
  })
  return manejarRespuesta(response)
}

export async function eliminarCorrelatividad(token, correlatividadId) {
  const response = await fetch(`${API_URL}/admin/correlatividades/${correlatividadId}`, {
    method: 'DELETE',
    headers: { Authorization: `Bearer ${token}` },
  })
  return manejarRespuesta(response)
}

// ---------- Planes en PDF y baja de carreras ----------

export async function eliminarCarrera(token, carreraId) {
  const response = await fetch(`${API_URL}/admin/carreras/${carreraId}`, {
    method: 'DELETE',
    headers: { Authorization: `Bearer ${token}` },
  })
  return manejarRespuesta(response)
}

// Devuelve el PDF como Blob junto con el nombre de archivo que propone el
// servidor, para poder ofrecerlo como descarga.
export async function descargarPlanPdf(token, carreraId) {
  const response = await fetch(`${API_URL}/admin/carreras/${carreraId}/pdf`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  if (!response.ok) return manejarRespuesta(response)
  const disposicion = response.headers.get('Content-Disposition') ?? ''
  const nombre = /filename="([^"]+)"/.exec(disposicion)?.[1] ?? 'plan.pdf'
  return { blob: await response.blob(), nombre }
}

function formularioConArchivo(archivo) {
  const formulario = new FormData()
  formulario.append('archivo', archivo)
  return formulario
}

// Lee el PDF y devuelve qué se importaría, sin guardar nada.
export async function vistaPreviaImportacion(token, archivo) {
  const response = await fetch(`${API_URL}/admin/carreras/importar/vista-previa`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${token}` },
    body: formularioConArchivo(archivo),
  })
  return manejarRespuesta(response)
}

// Se manda el mismo archivo otra vez: el servidor lo vuelve a validar antes
// de crear la carrera, en vez de confiar en la vista previa.
export async function importarCarrera(token, archivo) {
  const response = await fetch(`${API_URL}/admin/carreras/importar`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${token}` },
    body: formularioConArchivo(archivo),
  })
  return manejarRespuesta(response)
}
