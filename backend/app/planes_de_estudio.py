"""
Planes de estudio que ProyectAR trae cargados.

Hay dos tipos de plan:

- La Tecnicatura en Análisis de Sistemas (Plan 634) es el plan real, con el
  Régimen de Correlatividades oficial (Resolución 1328).
- Las otras seis carreras tienen las materias reales que dicta el IFES, pero
  la institución no publica sus correlatividades. Las que están acá son **de
  ejemplo**: las armó el equipo según el orden de cursada y el contenido de
  cada materia, para mostrar que el sistema funciona con varias carreras.
  Por eso esos planes tienen `correlatividades_oficiales=False`, y la
  interfaz lo avisa. El administrador las puede reemplazar por las oficiales
  desde el panel, sin tocar el código.

Cada correlatividad dice: para <tipo> la <materia> hace falta tener
<requiere> la <correlativa>. Para no repetir las dos condiciones de cada par
se usan tres formas, que son las que aparecen en el plan oficial:

- `encadenada`: para cursar hace falta la correlativa cursada, y para rendir
  el final, aprobada. Es la forma más común (Programación I → Programación II).
- `para_el_final`: se puede cursar sin la correlativa, pero para rendir el
  final hay que tenerla aprobada (Matemática I → Matemática II).
- `aprobada_para_cursar`: para cursar ya hace falta la correlativa aprobada.
  Es la que se usa para entrar a las prácticas profesionalizantes.

En las tecnicaturas, el final de la Práctica Profesionalizante II exige
todo el resto del plan aprobado, igual que en el plan oficial. Eso se
indica con `final_requiere_todo` en lugar de escribir una línea por materia.
"""
from .models import RequisitoEnum, TipoCorrelatividad

CURSAR, FINAL = TipoCorrelatividad.CURSAR, TipoCorrelatividad.FINAL
CURSADA, APROBADA = RequisitoEnum.CURSADA, RequisitoEnum.APROBADA


def encadenada(materia, correlativa):
    return [(materia, correlativa, CURSAR, CURSADA), (materia, correlativa, FINAL, APROBADA)]


def para_el_final(materia, correlativa):
    return [(materia, correlativa, FINAL, APROBADA)]


def aprobada_para_cursar(materia, *correlativas):
    condiciones = []
    for correlativa in correlativas:
        condiciones += [(materia, correlativa, CURSAR, APROBADA), (materia, correlativa, FINAL, APROBADA)]
    return condiciones


def _por_cuatrimestre(prefijo, cuatrimestres):
    """
    Las tecnicaturas se organizan en cuatrimestres. El mapa agrupa por año,
    así que el 1.º y 2.º cuatrimestre van al año 1, el 3.º y 4.º al año 2, y
    así. El código numera las materias dentro de cada año en el orden del
    plan, así que el orden de los cuatrimestres se conserva.
    """
    materias, numero_en_anio = [], {}
    for indice, nombres in enumerate(cuatrimestres):
        anio = indice // 2 + 1
        for nombre in nombres:
            numero_en_anio[anio] = numero_en_anio.get(anio, 0) + 1
            materias.append((f"{prefijo}-{anio:02d}-{numero_en_anio[anio]:02d}", nombre, anio))
    return materias


def _por_anio(prefijo, anios):
    return [
        (f"{prefijo}-{anio:02d}-{numero:02d}", nombre, anio)
        for anio, nombres in enumerate(anios, start=1)
        for numero, nombre in enumerate(nombres, start=1)
    ]


# ─────────────────────────────────────────────────────────────────────────
# Tecnicatura en Análisis de Sistemas — plan oficial
# ─────────────────────────────────────────────────────────────────────────
ANALISIS_DE_SISTEMAS = {
    "nombre": "Tecnicatura en Análisis de Sistemas",
    "plan": "Plan 634 — Resolución 1328",
    "correlatividades_oficiales": True,
    "materias": [
        ("634-01-01", "Matemática I", 1),
        ("634-01-02", "Sistemas de Computación I", 1),
        ("634-01-03", "Inglés I", 1),
        ("634-01-04", "Introducción al Pensamiento Lógico", 1),
        ("634-01-05", "Introducción a la Programación", 1),
        ("634-01-06", "Matemática II", 1),
        ("634-01-07", "Sistemas Operativos", 1),
        ("634-01-08", "Sistemas de Computación II", 1),
        ("634-02-01", "Programación I", 2),
        ("634-02-02", "Inglés II", 2),
        ("634-02-03", "Base de Datos", 2),
        ("634-02-04", "Análisis de Sistemas", 2),
        ("634-02-05", "Programación II", 2),
        ("634-02-06", "Organización de la Empresa", 2),
        ("634-02-07", "Diseño de Sistemas", 2),
        ("634-02-08", "Práctica Profesionalizante I", 2),
        ("634-03-01", "Práctica Profesionalizante II", 3),
        ("634-03-02", "Programación Web I", 3),
        ("634-03-03", "Redes", 3),
        ("634-03-04", "Nuevas Tendencias en Hardware", 3),
        ("634-03-05", "Programación Web II", 3),
        ("634-03-06", "Marketing Profesional", 3),
        ("634-03-07", "Nuevas Tendencias en Software", 3),
    ],
    # Transcripción literal del régimen oficial, por código.
    "correlatividades": [
        ("634-01-05", "634-01-04", CURSAR, CURSADA),
        ("634-01-05", "634-01-04", FINAL, APROBADA),
        ("634-01-06", "634-01-01", FINAL, APROBADA),
        ("634-01-08", "634-01-02", FINAL, APROBADA),
        ("634-02-01", "634-01-05", CURSAR, CURSADA),
        ("634-02-01", "634-01-05", FINAL, APROBADA),
        ("634-02-02", "634-01-03", CURSAR, CURSADA),
        ("634-02-02", "634-01-03", FINAL, APROBADA),
        ("634-02-05", "634-02-01", CURSAR, CURSADA),
        ("634-02-05", "634-02-01", FINAL, APROBADA),
        ("634-02-07", "634-02-04", CURSAR, CURSADA),
        ("634-02-07", "634-02-04", FINAL, APROBADA),
        ("634-02-08", "634-02-01", CURSAR, APROBADA),
        ("634-02-08", "634-02-04", CURSAR, APROBADA),
        ("634-02-08", "634-02-01", FINAL, APROBADA),
        ("634-02-08", "634-02-04", FINAL, APROBADA),
        ("634-03-02", "634-02-05", CURSAR, CURSADA),
        ("634-03-02", "634-02-05", FINAL, APROBADA),
        ("634-03-05", "634-03-02", CURSAR, CURSADA),
        ("634-03-05", "634-03-02", FINAL, APROBADA),
        ("634-03-01", "634-02-05", CURSAR, APROBADA),
        ("634-03-01", "634-02-07", CURSAR, APROBADA),
        ("634-03-01", "634-02-08", CURSAR, APROBADA),
    ],
    "final_requiere_todo": "634-03-01",
}


# ─────────────────────────────────────────────────────────────────────────
# Tecnicatura Superior en Soporte de Infraestructura de TI — 5 cuatrimestres
# ─────────────────────────────────────────────────────────────────────────
SOPORTE_IT = {
    "nombre": "Tecnicatura Superior en Soporte de Infraestructura de Tecnología de la Información",
    "plan": None,
    "correlatividades_oficiales": False,
    "materias": _por_cuatrimestre("SIT", [
        ["Matemática I", "Informática I", "Inglés I", "Lógica y Programación"],
        ["Organización de Computadoras I", "Matemática II", "Sistemas Operativos",
         "Introducción a las Redes de Datos"],
        ["Organización de Computadoras II", "Inglés Técnico", "Servidores de Redes I", "Redes I"],
        ["Servidores de Redes II", "Organización de la Empresa", "Redes II",
         "Práctica Profesionalizante I", "Seguridad Informática I"],
        ["Redes III", "Seguridad Informática II", "Práctica Profesionalizante II",
         "Derecho Informático"],
    ]),
    "correlatividades": [
        *para_el_final("Matemática II", "Matemática I"),
        # Cómo está hecha una computadora y el sistema que la maneja parten
        # de los conceptos de Informática I.
        *encadenada("Organización de Computadoras I", "Informática I"),
        *encadenada("Sistemas Operativos", "Informática I"),
        *encadenada("Organización de Computadoras II", "Organización de Computadoras I"),
        *encadenada("Inglés Técnico", "Inglés I"),
        # Un servidor de red es un sistema operativo prestando servicios en
        # una red: necesita las dos bases.
        *encadenada("Servidores de Redes I", "Sistemas Operativos"),
        *encadenada("Servidores de Redes I", "Introducción a las Redes de Datos"),
        *encadenada("Redes I", "Introducción a las Redes de Datos"),
        *encadenada("Servidores de Redes II", "Servidores de Redes I"),
        *encadenada("Redes II", "Redes I"),
        # Proteger una infraestructura exige entender la red.
        *encadenada("Seguridad Informática I", "Redes I"),
        *aprobada_para_cursar("Práctica Profesionalizante I", "Servidores de Redes I", "Redes I"),
        *encadenada("Redes III", "Redes II"),
        *encadenada("Seguridad Informática II", "Seguridad Informática I"),
        *aprobada_para_cursar("Práctica Profesionalizante II", "Práctica Profesionalizante I",
                              "Servidores de Redes II", "Redes II"),
    ],
    "final_requiere_todo": "Práctica Profesionalizante II",
}


# ─────────────────────────────────────────────────────────────────────────
# Traductorado Público en Inglés — 4 años
# ─────────────────────────────────────────────────────────────────────────
TRADUCTORADO = {
    "nombre": "Traductorado Público en Inglés",
    "plan": None,
    "correlatividades_oficiales": False,
    "materias": _por_anio("TPI", [
        ["Lengua Inglesa I", "Lectura, Escritura y Oralidad", "Fonética y Fonología Inglesa I",
         "Lengua Española", "Introducción al Discurso Académico", "Introducción a la Traducción",
         "Panorama de la Cultura de los Pueblos de Habla Inglesa I",
         "Panorama de la Cultura de los Pueblos de Habla Inglesa II"],
        ["Lengua Inglesa II", "Lengua y Literatura Española", "Fonética y Fonología Inglesa II",
         "Teoría y Práctica de la Traducción", "Historia Social Argentina y Latinoamericana",
         "Estudios Socioculturales y Literarios", "Gramática Inglesa I",
         "Elementos de Derecho Aplicados a la Traducción I",
         "Elementos de Derecho Aplicados a la Traducción II"],
        ["Lengua Inglesa III", "Fonética y Fonología Inglesa III", "Literatura en Lengua Inglesa I",
         "Gramática Inglesa II", "Teoría y Práctica de la Traducción Técnica I",
         "Teoría y Práctica de la Traducción Científica I",
         "Teoría y Práctica de la Traducción Jurídica I"],
        ["Lengua Inglesa IV", "Lingüística Aplicada a la Traducción",
         "Literatura en Lengua Inglesa II", "Teoría y Práctica de la Traducción Jurídica II",
         "Teoría y Práctica de la Traducción Técnica II", "Práctica Profesional",
         "Análisis Contrastivo del Inglés y el Español",
         "Herramientas Informáticas Aplicadas a la Traducción",
         "Documentación, Edición y Revisión"],
    ]),
    "correlatividades": [
        # Las tres líneas troncales: la lengua, la fonética y la gramática
        # se cursan en orden.
        *encadenada("Lengua Inglesa II", "Lengua Inglesa I"),
        *encadenada("Lengua Inglesa III", "Lengua Inglesa II"),
        *encadenada("Lengua Inglesa IV", "Lengua Inglesa III"),
        *encadenada("Fonética y Fonología Inglesa II", "Fonética y Fonología Inglesa I"),
        *encadenada("Fonética y Fonología Inglesa III", "Fonética y Fonología Inglesa II"),
        *encadenada("Gramática Inglesa I", "Lengua Inglesa I"),
        *encadenada("Gramática Inglesa II", "Gramática Inglesa I"),
        *para_el_final("Panorama de la Cultura de los Pueblos de Habla Inglesa II",
                       "Panorama de la Cultura de los Pueblos de Habla Inglesa I"),
        *encadenada("Lengua y Literatura Española", "Lengua Española"),
        # Traducir exige manejar las dos lenguas y la introducción teórica.
        *encadenada("Teoría y Práctica de la Traducción", "Introducción a la Traducción"),
        *encadenada("Teoría y Práctica de la Traducción", "Lengua Inglesa I"),
        *encadenada("Estudios Socioculturales y Literarios",
                    "Panorama de la Cultura de los Pueblos de Habla Inglesa II"),
        *para_el_final("Elementos de Derecho Aplicados a la Traducción II",
                       "Elementos de Derecho Aplicados a la Traducción I"),
        *encadenada("Literatura en Lengua Inglesa I", "Estudios Socioculturales y Literarios"),
        *encadenada("Literatura en Lengua Inglesa II", "Literatura en Lengua Inglesa I"),
        # Las traducciones especializadas parten de la teoría general; la
        # jurídica además necesita la base de derecho.
        *encadenada("Teoría y Práctica de la Traducción Técnica I",
                    "Teoría y Práctica de la Traducción"),
        *encadenada("Teoría y Práctica de la Traducción Científica I",
                    "Teoría y Práctica de la Traducción"),
        *encadenada("Teoría y Práctica de la Traducción Jurídica I",
                    "Teoría y Práctica de la Traducción"),
        *encadenada("Teoría y Práctica de la Traducción Jurídica I",
                    "Elementos de Derecho Aplicados a la Traducción II"),
        *encadenada("Teoría y Práctica de la Traducción Técnica II",
                    "Teoría y Práctica de la Traducción Técnica I"),
        *encadenada("Teoría y Práctica de la Traducción Jurídica II",
                    "Teoría y Práctica de la Traducción Jurídica I"),
        *encadenada("Lingüística Aplicada a la Traducción", "Gramática Inglesa II"),
        *encadenada("Análisis Contrastivo del Inglés y el Español", "Gramática Inglesa II"),
        *encadenada("Documentación, Edición y Revisión",
                    "Teoría y Práctica de la Traducción Científica I"),
        # A la práctica profesional se llega con las tres traducciones
        # especializadas aprobadas.
        *aprobada_para_cursar("Práctica Profesional",
                              "Teoría y Práctica de la Traducción Técnica I",
                              "Teoría y Práctica de la Traducción Científica I",
                              "Teoría y Práctica de la Traducción Jurídica I"),
    ],
    "final_requiere_todo": None,
}


# ─────────────────────────────────────────────────────────────────────────
# Geología e Hidrocarburos comparten el primer año
# ─────────────────────────────────────────────────────────────────────────
_PRIMER_ANIO_GEOCIENCIAS = [
    ["Procesos Comunicacionales", "Geología", "Herramientas Matemáticas", "Física"],
    ["Relaciones Humanas", "Química Aplicada", "Inglés", "Informática"],
]
_CORRELATIVAS_COMUNES_GEOCIENCIAS = [
    # Los dos sistemas de gestión se construyen uno sobre otro: calidad,
    # después seguridad, y al final el sistema integrado con lo ambiental.
    *encadenada("Sistema de Gestión de Seguridad – OSHA 18000 – IRAM 3800",
                "Seguridad e Higiene Laboral"),
    *encadenada("Sistema de Gestión de Seguridad – OSHA 18000 – IRAM 3800",
                "Sistema de Gestión de Calidad – ISO 9000/08"),
    *encadenada("Impacto Ambiental", "Legislación"),
    *encadenada("Sistema de Gestión Ambiental e Integrado", "Impacto Ambiental"),
    *encadenada("Sistema de Gestión Ambiental e Integrado",
                "Sistema de Gestión de Seguridad – OSHA 18000 – IRAM 3800"),
]

GEOLOGIA = {
    "nombre": "Tecnicatura Superior en Geología",
    "plan": None,
    "correlatividades_oficiales": False,
    "materias": _por_cuatrimestre("GEO", [
        *_PRIMER_ANIO_GEOCIENCIAS,
        ["Sistema de Gestión de Calidad – ISO 9000/08", "Geología Estructural", "Legislación",
         "Minerales y Petrología", "Seguridad e Higiene Laboral"],
        ["Geofísica", "Topografía y Geodesia", "Impacto Ambiental", "Práctica Profesionalizante I"],
        ["Sistema de Gestión de Seguridad – OSHA 18000 – IRAM 3800", "Geoquímica", "Geomorfología",
         "Práctica Profesionalizante II"],
        ["Geología, Gas y Petróleo", "Mineralogía y Análisis de Minas",
         "Sistema de Gestión Ambiental e Integrado"],
    ]),
    "correlatividades": [
        *_CORRELATIVAS_COMUNES_GEOCIENCIAS,
        *encadenada("Geología Estructural", "Geología"),
        *encadenada("Minerales y Petrología", "Geología"),
        *encadenada("Minerales y Petrología", "Química Aplicada"),
        # Geofísica mide propiedades físicas de las estructuras.
        *encadenada("Geofísica", "Física"),
        *encadenada("Geofísica", "Geología Estructural"),
        *encadenada("Topografía y Geodesia", "Herramientas Matemáticas"),
        *aprobada_para_cursar("Práctica Profesionalizante I",
                              "Geología Estructural", "Minerales y Petrología"),
        *encadenada("Geoquímica", "Química Aplicada"),
        *encadenada("Geoquímica", "Minerales y Petrología"),
        *encadenada("Geomorfología", "Topografía y Geodesia"),
        *aprobada_para_cursar("Práctica Profesionalizante II", "Práctica Profesionalizante I",
                              "Geofísica", "Topografía y Geodesia"),
        *encadenada("Geología, Gas y Petróleo", "Geofísica"),
        *encadenada("Geología, Gas y Petróleo", "Geoquímica"),
        *encadenada("Mineralogía y Análisis de Minas", "Minerales y Petrología"),
    ],
    "final_requiere_todo": "Práctica Profesionalizante II",
}

HIDROCARBUROS = {
    "nombre": "Tecnicatura Superior en Hidrocarburos",
    "plan": None,
    "correlatividades_oficiales": False,
    "materias": _por_cuatrimestre("HID", [
        *_PRIMER_ANIO_GEOCIENCIAS,
        ["Sistema de Gestión de Calidad – ISO 9000/08", "Perforación", "Legislación",
         "Perfilaje de Pozos", "Seguridad e Higiene Laboral"],
        ["Reservorios", "Terminación y Reparación de Pozos", "Impacto Ambiental",
         "Mecánica Aplicada", "Práctica Profesionalizante I"],
        ["Sistema de Gestión de Seguridad – OSHA 18000 – IRAM 3800", "Operación de Plantas de Gas",
         "Procesos de Producción", "Práctica Profesionalizante II"],
        ["Tecnología e Implementación y Control", "Operación de Plantas de Agua y Petróleo",
         "Sistema de Gestión Ambiental e Integrado"],
    ]),
    "correlatividades": [
        *_CORRELATIVAS_COMUNES_GEOCIENCIAS,
        # El pozo: primero se perfora y se registra, después se estudia el
        # reservorio y se termina el pozo para producir.
        *encadenada("Perforación", "Geología"),
        *encadenada("Perforación", "Física"),
        *encadenada("Perfilaje de Pozos", "Geología"),
        *encadenada("Reservorios", "Perfilaje de Pozos"),
        *encadenada("Terminación y Reparación de Pozos", "Perforación"),
        *encadenada("Mecánica Aplicada", "Física"),
        *aprobada_para_cursar("Práctica Profesionalizante I", "Perforación", "Perfilaje de Pozos"),
        *encadenada("Operación de Plantas de Gas", "Química Aplicada"),
        *encadenada("Operación de Plantas de Gas", "Mecánica Aplicada"),
        *encadenada("Procesos de Producción", "Reservorios"),
        *encadenada("Procesos de Producción", "Terminación y Reparación de Pozos"),
        *aprobada_para_cursar("Práctica Profesionalizante II", "Práctica Profesionalizante I",
                              "Reservorios", "Terminación y Reparación de Pozos"),
        *encadenada("Tecnología e Implementación y Control", "Procesos de Producción"),
        *encadenada("Operación de Plantas de Agua y Petróleo", "Procesos de Producción"),
    ],
    "final_requiere_todo": "Práctica Profesionalizante II",
}


# ─────────────────────────────────────────────────────────────────────────
# Profesorado de Educación Física — 4 años
# ─────────────────────────────────────────────────────────────────────────
EDUCACION_FISICA = {
    "nombre": "Profesorado de Educación Física",
    "plan": None,
    "correlatividades_oficiales": False,
    "materias": _por_anio("PEF", [
        ["Psicología Educacional", "Didáctica General", "Lectura y Escritura de Textos Académicos",
         "Biomotricidad I", "Prácticas de Movimientos Expresivos", "Prácticas Atléticas",
         "Prácticas Lúdicas", "Prácticas Deportivas I", "Práctica Docente I"],
        ["Pedagogía", "Historia Social Argentina y Latinoamericana", "Tecnologías y Alfabetizaciones",
         "Biomotricidad II", "Prácticas Gimnásticas I", "Prácticas Acuáticas y su Enseñanza",
         "Prácticas Deportivas II", "Didáctica de la Educación Física", "Práctica Docente II",
         "Sujetos de la Educación I", "Sujetos de la Educación II"],
        ["Filosofía y Educación", "Sociología y Educación", "Prácticas Gimnásticas II",
         "Prácticas de Ambientes Naturales", "Prácticas Deportivas III",
         "Educación Física y Discapacidad", "Didáctica de la Educación Física II",
         "Práctica y Residencia I", "Historia de la Educación Física", "EDI N.º 1", "EDI N.º 2"],
        ["E.S.I. y Género", "Investigación de la Educación Física", "Juegos y Deportes Regionales",
         "Prácticas Deportivas IV", "Práctica y Residencia II", "Cultura y Educación",
         "EDI N.º 3", "EDI N.º 4", "EDI N.º 5"],
    ]),
    "correlatividades": [
        # El eje de un profesorado es la práctica: docente I y II, después
        # las dos residencias, cada una con su didáctica.
        *encadenada("Práctica Docente II", "Práctica Docente I"),
        *encadenada("Práctica Docente II", "Didáctica General"),
        *encadenada("Didáctica de la Educación Física", "Didáctica General"),
        *encadenada("Didáctica de la Educación Física II", "Didáctica de la Educación Física"),
        *aprobada_para_cursar("Práctica y Residencia I",
                              "Práctica Docente II", "Didáctica de la Educación Física"),
        *aprobada_para_cursar("Práctica y Residencia II",
                              "Práctica y Residencia I", "Didáctica de la Educación Física II"),
        # Las prácticas corporales, cada una sobre la anterior.
        *encadenada("Biomotricidad II", "Biomotricidad I"),
        *encadenada("Prácticas Deportivas II", "Prácticas Deportivas I"),
        *encadenada("Prácticas Deportivas III", "Prácticas Deportivas II"),
        *encadenada("Prácticas Deportivas IV", "Prácticas Deportivas III"),
        *encadenada("Prácticas Gimnásticas II", "Prácticas Gimnásticas I"),
        *encadenada("Educación Física y Discapacidad", "Biomotricidad II"),
        # El trayecto de formación general.
        *encadenada("Sujetos de la Educación I", "Psicología Educacional"),
        *para_el_final("Sujetos de la Educación II", "Sujetos de la Educación I"),
        *encadenada("Filosofía y Educación", "Pedagogía"),
        *para_el_final("Sociología y Educación", "Pedagogía"),
        *para_el_final("Historia de la Educación Física", "Historia Social Argentina y Latinoamericana"),
        *para_el_final("Tecnologías y Alfabetizaciones", "Lectura y Escritura de Textos Académicos"),
        *para_el_final("E.S.I. y Género", "Sujetos de la Educación II"),
        *encadenada("Cultura y Educación", "Sociología y Educación"),
        *encadenada("Investigación de la Educación Física", "Filosofía y Educación"),
    ],
    "final_requiere_todo": None,
}


# ─────────────────────────────────────────────────────────────────────────
# Tecnicatura Superior en Marketing — 6 cuatrimestres
# ─────────────────────────────────────────────────────────────────────────
MARKETING = {
    "nombre": "Tecnicatura Superior en Marketing",
    "plan": None,
    "correlatividades_oficiales": False,
    "materias": _por_cuatrimestre("MKT", [
        ["Comprensión y Producción de Textos", "Herramientas Matemáticas",
         "Fundamentos de Economía", "Psicología Social"],
        ["Derecho", "Contabilidad", "Introducción al Marketing", "Administración"],
        ["Informática", "Inglés I", "Elementos de Costos y Presupuesto", "Marketing I"],
        ["Política de Comunicaciones", "Estadística", "Inglés II", "Informática Aplicada",
         "Práctica Profesionalizante I"],
        ["Herramientas Informáticas para la Planificación", "Administración y Control de Procesos",
         "Investigación de Mercado", "Políticas de Productos", "Marketing en Internet",
         "Práctica Profesionalizante II"],
        ["Política de Precios", "Comercio Exterior", "Canales de Distribución",
         "Ética y Deontología Profesional"],
    ]),
    "correlatividades": [
        *para_el_final("Introducción al Marketing", "Fundamentos de Economía"),
        *encadenada("Elementos de Costos y Presupuesto", "Contabilidad"),
        *encadenada("Marketing I", "Introducción al Marketing"),
        *encadenada("Política de Comunicaciones", "Marketing I"),
        *encadenada("Estadística", "Herramientas Matemáticas"),
        *encadenada("Inglés II", "Inglés I"),
        *encadenada("Informática Aplicada", "Informática"),
        *aprobada_para_cursar("Práctica Profesionalizante I", "Marketing I", "Administración"),
        *encadenada("Herramientas Informáticas para la Planificación", "Informática Aplicada"),
        *encadenada("Administración y Control de Procesos", "Administración"),
        # Investigar un mercado es aplicar estadística a una pregunta de
        # marketing.
        *encadenada("Investigación de Mercado", "Estadística"),
        *encadenada("Investigación de Mercado", "Marketing I"),
        *encadenada("Políticas de Productos", "Marketing I"),
        *encadenada("Marketing en Internet", "Política de Comunicaciones"),
        *aprobada_para_cursar("Práctica Profesionalizante II", "Práctica Profesionalizante I",
                              "Política de Comunicaciones", "Elementos de Costos y Presupuesto"),
        # Las tres "P" del último cuatrimestre parten del producto.
        *encadenada("Política de Precios", "Elementos de Costos y Presupuesto"),
        *encadenada("Política de Precios", "Políticas de Productos"),
        *encadenada("Canales de Distribución", "Políticas de Productos"),
        *encadenada("Comercio Exterior", "Inglés II"),
    ],
    "final_requiere_todo": "Práctica Profesionalizante II",
}


# ─────────────────────────────────────────────────────────────────────────
# Tecnicatura en Desarrollo de Software — 6 cuatrimestres + PP II anual
# ─────────────────────────────────────────────────────────────────────────
DESARROLLO_DE_SOFTWARE = {
    "nombre": "Tecnicatura en Desarrollo de Software",
    "plan": None,
    "correlatividades_oficiales": False,
    "materias": _por_cuatrimestre("DSW", [
        ["Matemática I", "Informática I", "Inglés", "Introducción al Pensamiento Lógico"],
        ["Introducción a la Programación", "Matemática II", "Sistemas Operativos", "Informática II"],
        ["Programación I", "Inglés Técnico", "Base de Datos", "Análisis de Sistemas"],
        ["Programación II", "Organización de la Empresa", "Diseño de Sistemas",
         "Práctica Profesional I"],
        # La Práctica Profesionalizante II es anual: ocupa todo el tercer año.
        ["Práctica Profesionalizante II", "Programación Web", "Redes", "Diseño de Interfaces"],
        ["Programación Mobile", "Marketing Profesional", "Taller de Testing"],
    ]),
    # Es la carrera más parecida a Análisis de Sistemas, así que donde las
    # materias coinciden se repite el régimen oficial de esa carrera.
    "correlatividades": [
        *encadenada("Introducción a la Programación", "Introducción al Pensamiento Lógico"),
        *para_el_final("Matemática II", "Matemática I"),
        *para_el_final("Informática II", "Informática I"),
        *encadenada("Programación I", "Introducción a la Programación"),
        *encadenada("Inglés Técnico", "Inglés"),
        *encadenada("Programación II", "Programación I"),
        *encadenada("Diseño de Sistemas", "Análisis de Sistemas"),
        *aprobada_para_cursar("Práctica Profesional I", "Programación I", "Análisis de Sistemas"),
        *aprobada_para_cursar("Práctica Profesionalizante II", "Programación II",
                              "Diseño de Sistemas", "Práctica Profesional I"),
        *encadenada("Programación Web", "Programación II"),
        # Una aplicación móvil consume los mismos servicios web que se
        # construyen en Programación Web.
        *encadenada("Programación Mobile", "Programación Web"),
        *encadenada("Diseño de Interfaces", "Diseño de Sistemas"),
        *encadenada("Taller de Testing", "Programación II"),
    ],
    "final_requiere_todo": "Práctica Profesionalizante II",
}


# ─────────────────────────────────────────────────────────────────────────
# Tecnicatura en Ciencia de Datos e Inteligencia Artificial — 5 cuatrimestres
# ─────────────────────────────────────────────────────────────────────────
CIENCIA_DE_DATOS = {
    "nombre": "Tecnicatura en Ciencia de Datos e Inteligencia Artificial",
    "plan": None,
    "correlatividades_oficiales": False,
    "materias": _por_cuatrimestre("CDI", [
        ["Matemática I", "Informática I", "Inglés", "Programación I",
         "Comunicación, Tecnología y Sociedad"],
        ["Matemática II", "Informática II", "Inteligencia Artificial", "Programación II"],
        ["Programación III", "Inglés Técnico", "Base de Datos", "Ciencias de Datos"],
        ["Programación IV", "Organización de la Empresa", "Minería de Datos",
         "Práctica Profesionalizante I", "Machine Learning"],
        ["Procesamiento de Imágenes", "Programación V", "Práctica Profesionalizante II",
         "Procesamiento del Habla"],
    ]),
    "correlatividades": [
        *para_el_final("Matemática II", "Matemática I"),
        *para_el_final("Informática II", "Informática I"),
        *encadenada("Inglés Técnico", "Inglés"),
        # La línea de programación, una sobre otra.
        *encadenada("Programación II", "Programación I"),
        *encadenada("Programación III", "Programación II"),
        *encadenada("Programación IV", "Programación III"),
        *encadenada("Programación V", "Programación IV"),
        # Ciencia de datos es estadística aplicada: parte de la matemática.
        *encadenada("Ciencias de Datos", "Matemática II"),
        *encadenada("Minería de Datos", "Ciencias de Datos"),
        *para_el_final("Minería de Datos", "Base de Datos"),
        # Aprender de datos junta las dos bases: los datos y la IA.
        *encadenada("Machine Learning", "Ciencias de Datos"),
        *encadenada("Machine Learning", "Inteligencia Artificial"),
        *encadenada("Procesamiento de Imágenes", "Machine Learning"),
        *encadenada("Procesamiento del Habla", "Machine Learning"),
        *aprobada_para_cursar("Práctica Profesionalizante I", "Programación III", "Ciencias de Datos"),
        *aprobada_para_cursar("Práctica Profesionalizante II", "Práctica Profesionalizante I",
                              "Machine Learning", "Programación IV"),
    ],
    "final_requiere_todo": "Práctica Profesionalizante II",
}


# Las carreras que trae el sistema cargadas (las carga el seed).
PLANES = [
    ANALISIS_DE_SISTEMAS,
    SOPORTE_IT,
    TRADUCTORADO,
    GEOLOGIA,
    HIDROCARBUROS,
    EDUCACION_FISICA,
    MARKETING,
]

# Estas dos NO las carga el seed a propósito: existen solo como PDF
# (docs/planes/) para mostrar que un plan nuevo se suma importando su PDF
# desde la administración.
PLANES_PARA_IMPORTAR = [
    DESARROLLO_DE_SOFTWARE,
    CIENCIA_DE_DATOS,
]


def correlatividades_resueltas(plan) -> list[tuple[str, str, TipoCorrelatividad, RequisitoEnum]]:
    """
    Devuelve las correlatividades del plan con códigos de materia, sin
    importar si se escribieron por código o por nombre, y con las del
    final que exige todo el plan ya expandidas. Falla si alguna materia
    no existe en el plan: un error de tipeo no puede pasar en silencio.
    """
    codigo_de = {}
    for codigo, nombre, _ in plan["materias"]:
        codigo_de[codigo] = codigo
        codigo_de[nombre] = codigo

    def resolver(referencia):
        if referencia not in codigo_de:
            raise ValueError(f"{plan['nombre']}: no existe la materia '{referencia}'")
        return codigo_de[referencia]

    resueltas = [
        (resolver(materia), resolver(correlativa), tipo, requiere)
        for materia, correlativa, tipo, requiere in plan["correlatividades"]
    ]

    if plan["final_requiere_todo"]:
        practica = resolver(plan["final_requiere_todo"])
        ya_pedidas = {(m, c) for m, c, tipo, _ in resueltas if m == practica and tipo == FINAL}
        for codigo, _, _ in plan["materias"]:
            if codigo != practica and (practica, codigo) not in ya_pedidas:
                resueltas.append((practica, codigo, FINAL, APROBADA))

    return resueltas
