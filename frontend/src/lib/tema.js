// El modo claro/oscuro. Lo usa MainLayout (el botón del sol y la luna). Ojo: index.html tiene un script
// que aplica el tema antes de que cargue React, así la página no parpadea en blanco.

export const CLAVE_TEMA = 'proyectar-tema'

// El tema que eligió el usuario la última vez, si hay uno guardado.
export function temaGuardado() {
  try {
    return localStorage.getItem(CLAVE_TEMA)
  } catch {
    // Modo privado o almacenamiento bloqueado: seguimos con el tema del sistema.
    return null
  }
}

// Si nunca eligió, usamos el del sistema operativo.
export function temaInicial() {
  return (
    temaGuardado() ??
    (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'oscuro' : 'claro')
  )
}

// Cambia el tema y lo recuerda. Tailwind pinta en oscuro todo lo que tiene "dark:" cuando el <html> tiene la clase dark.
export function aplicarTema(tema) {
  document.documentElement.classList.toggle('dark', tema === 'oscuro')
  try {
    localStorage.setItem(CLAVE_TEMA, tema)
  } catch {
    // Si el navegador no deja guardar (modo privado), el tema cambia igual; solo no se recuerda.
  }
}
