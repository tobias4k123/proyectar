# Planes de estudio en PDF

Cada PDF tiene el formato que ProyectAR sabe leer para importar una carrera:

- Arriba: **Carrera**, **Plan** y si las **Correlatividades** son oficiales o de ejemplo.
- Una tabla con una fila por materia: *Código · Materia · Año · Para cursar: cursada · Para cursar: aprobada · Para el final: aprobada*. Las correlativas van por código, separadas por comas. «Todo el plan» significa todas las demás materias de la carrera.

| Carpeta | Qué hay |
|---|---|
| `cargadas/` | Las 7 carreras que el sistema trae cargadas. Sirven de referencia y de plantilla |
| `para-importar/` | Desarrollo de Software y Ciencia de Datos e IA. No están en la base: se suman importando estos PDF desde la administración |

Solo la Tecnicatura en Análisis de Sistemas tiene las correlatividades oficiales. Las demás son de ejemplo (ver `backend/app/planes_de_estudio.py`).

Para volver a generarlos después de cambiar un plan:

```bash
cd backend
python -m app.generar_pdfs_planes ../docs/planes
```
