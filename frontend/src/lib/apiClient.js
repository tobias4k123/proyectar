// Todos los pedidos a la API salen de acá: una función por ruta del backend. Las pantallas nunca usan fetch directo.
// Cada función devuelve lo que responde la API o tira un error con el mensaje que mandó el backend.

import { useAuthStore } from '../store/useAuthStore'
import { queryClient } from './queryClient'

// A dónde mandamos los pedidos. En desarrollo es http://localhost:8000 (docker-compose.yml);
// en Render es /api, porque la API y la interfaz están en el mismo servidor (Dockerfile.render).
const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

// La usan todas las funciones de abajo para leer la respuesta de la API.
async function manejarRespuesta(response) {
  if (!response.ok) {
    // Si la API dice 401 (token vencido o inválido), cerramos la sesión y vaciamos la memoria de TanStack Query.
    // ProtectedRoute ve que ya no hay sesión y nos manda al login.
    if (response.status === 401 && useAuthStore.getState().isAuthenticated) {
      useAuthStore.getState().logout()
      queryClient.clear()
    }

    // Si el backend mandó un "detail" (por ejemplo "La materia no pertenece a su carrera"), ese es el mensaje que mostramos.
    let detalle = 'Ocurrió un error inesperado. Intente nuevamente.'
    try {
      const cuerpo = await response.json()
      if (cuerpo?.detail) detalle = cuerpo.detail
    } catch {
      // La respuesta no era JSON (por ejemplo, el servidor caído): nos quedamos con el mensaje genérico.
    }
    throw new Error(detalle)
  }

  // 204 es "salió bien, sin contenido" (los DELETE): no hay JSON para leer.
  if (response.status === 204) return null
  return response.json()
}

// Login: va a routers/auth.py. Lo mandamos como formulario (username y password) porque así lo pide
// OAuth2PasswordRequestForm del backend; el email viaja en el campo username.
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

// Registro: va a POST /auth/register (auth.py).
export async function registrar(nombre, email, password, carreraId) {
  const response = await fetch(`${API_URL}/auth/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ nombre, email, password, carrera_id: carreraId }),
  })
  return manejarRespuesta(response)
}

// La lista de carreras: GET /carreras (routers/carreras.py). Es pública, por eso no lleva token.
export async function listarCarreras() {
  const response = await fetch(`${API_URL}/carreras`)
  return manejarRespuesta(response)
}

// Cambiar de carrera: PUT /alumnos/me/carrera (alumnos.py). El historial no se borra.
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

// "¿Quién soy?": GET /auth/me. Lo usamos después del login y en useUsuarioActual.js.
export async function obtenerUsuarioActual(token) {
  const response = await fetch(`${API_URL}/auth/me`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  return manejarRespuesta(response)
}

// El grafo del alumno: GET /grafo (routers/grafo.py).
export async function obtenerGrafo(token) {
  const response = await fetch(`${API_URL}/grafo`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  return manejarRespuesta(response)
}

// La simulación: GET /grafo/simulacion. Las materias van en la dirección, repitiendo materias_aprobadas=
// una vez por materia. Mi Carrera usa siempre esta: sin materias simuladas devuelve el grafo real.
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

// El panel de avance de Inicio: GET /alumnos/me/dashboard.
export async function obtenerDashboard(token) {
  const response = await fetch(`${API_URL}/alumnos/me/dashboard`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  return manejarRespuesta(response)
}

// Cargar una materia: el PUT del historial (alumnos.py). Lo usa AccionesMateria.jsx.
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

// Corregir un registro: DELETE del historial. La materia vuelve a "sin cursar".
export async function eliminarHistorial(token, materiaId) {
  const response = await fetch(`${API_URL}/alumnos/me/historial/${materiaId}`, {
    method: 'DELETE',
    headers: { Authorization: `Bearer ${token}` },
  })
  return manejarRespuesta(response)
}

// De acá para abajo es todo del panel de administración (routers/admin.py). Si no somos admin, la API responde 403.
// Crear y editar carreras: los usa ModalCarrera.jsx.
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

// Materias de una carrera: las usan Admin.jsx, TabMaterias.jsx y ModalMateria.jsx.
export async function listarMateriasAdmin(token, carreraId) {
  const response = await fetch(`${API_URL}/admin/materias?carrera_id=${carreraId}`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  return manejarRespuesta(response)
}

// Crear, editar y borrar materias: POST, PUT y DELETE de /admin/materias. Los usan ModalMateria y TabMaterias.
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

// Correlatividades de una carrera: las usan TabCorrelatividades.jsx y ModalCorrelatividad.jsx.
export async function listarCorrelatividadesAdmin(token, carreraId) {
  const response = await fetch(`${API_URL}/admin/correlatividades?carrera_id=${carreraId}`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  return manejarRespuesta(response)
}

// Crear y borrar correlatividades: los usan ModalCorrelatividad y TabCorrelatividades.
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

// Eliminar una carrera con todo su plan. Si tiene alumnos, el backend responde 409.
export async function eliminarCarrera(token, carreraId) {
  const response = await fetch(`${API_URL}/admin/carreras/${carreraId}`, {
    method: 'DELETE',
    headers: { Authorization: `Bearer ${token}` },
  })
  return manejarRespuesta(response)
}

// Descargar el PDF del plan (lo genera plan_pdf.py en el backend). No es JSON: devolvemos el archivo
// y el nombre que viene en el encabezado Content-Disposition.
export async function descargarPlanPdf(token, carreraId) {
  const response = await fetch(`${API_URL}/admin/carreras/${carreraId}/pdf`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  if (!response.ok) return manejarRespuesta(response)
  const disposicion = response.headers.get('Content-Disposition') ?? ''
  const nombre = /filename="([^"]+)"/.exec(disposicion)?.[1] ?? 'plan.pdf'
  return { blob: await response.blob(), nombre }
}

// Arma el formulario con el PDF en el campo "archivo", que es el nombre que espera admin.py.
function formularioConArchivo(archivo) {
  const formulario = new FormData()
  formulario.append('archivo', archivo)
  return formulario
}

// Importar desde PDF en dos pasos: primero la vista previa (no guarda nada) y después la importación de verdad.
// Los usa ModalImportarPdf.jsx.
export async function vistaPreviaImportacion(token, archivo) {
  const response = await fetch(`${API_URL}/admin/carreras/importar/vista-previa`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${token}` },
    body: formularioConArchivo(archivo),
  })
  return manejarRespuesta(response)
}

export async function importarCarrera(token, archivo) {
  const response = await fetch(`${API_URL}/admin/carreras/importar`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${token}` },
    body: formularioConArchivo(archivo),
  })
  return manejarRespuesta(response)
}
