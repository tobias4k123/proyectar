# Genera los PDF de todas las carreras en docs/planes/: las cargadas y las dos para importar.
# Usa el mismo generador que el botón Descargar PDF (plan_pdf.py).
# Se corre con: python -m app.generar_pdfs_planes docs/planes

import sys
from pathlib import Path

from .plan_pdf import generar_pdf, nombre_de_archivo, plan_desde_definicion
from .planes_de_estudio import PLANES, PLANES_PARA_IMPORTAR


# Un PDF por carrera, separados en las carpetas cargadas/ y para-importar/.
def generar(carpeta: Path) -> list[Path]:
    generados = []
    for subcarpeta, planes in (("cargadas", PLANES), ("para-importar", PLANES_PARA_IMPORTAR)):
        destino = carpeta / subcarpeta
        destino.mkdir(parents=True, exist_ok=True)
        for definicion in planes:
            ruta = destino / nombre_de_archivo(definicion["nombre"])
            ruta.write_bytes(generar_pdf(plan_desde_definicion(definicion)))
            generados.append(ruta)
    return generados


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Uso: python -m app.generar_pdfs_planes <carpeta de salida>")
        sys.exit(1)
    for ruta in generar(Path(sys.argv[1])):
        print(ruta)
