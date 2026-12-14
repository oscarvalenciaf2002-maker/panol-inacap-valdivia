"""Catálogo académico INACAP Valdivia: carreras -> semestres -> asignaturas.

La carga es idempotente: se puede ejecutar varias veces sin duplicar datos
(ver `cargar_catalogo` y el comando `python manage.py cargar_catalogo`).
"""

# --- Mallas por familia de carrera ------------------------------------------
# Las carreras Técnico comparten exactamente los semestres 1° a 4° de su
# carrera de Ingeniería equivalente.

_MANTENIMIENTO = {
    1: [
        "Mantenimiento Base Mecánico",
        "Medición y Verificación",
        "Lectura de Manuales e Interpretación de Planos",
    ],
    2: [
        "Electricidad Aplicada al Mantenimiento",
        "Mantenimiento de Sistemas Hidráulicos y Neumáticos",
        "Mantenimiento de Bombas",
        "Materiales para Sistemas Mecánicos de Equipos Fijos",
    ],
    3: [
        "Mantenimiento Sistemas de Transmisión",
        "Mantenimiento de Sistemas Electrohidráulicos y Electroneumáticos",
        "Mantenimiento de Bombas Avanzado",
    ],
    4: [
        "Mantenimiento Sistemas de Transmisión Avanzado",
        "Técnicas de Ultrasonido y Termografía para el Mantenimiento",
        "Análisis de Vibraciones en Máquinas y Equipos Industriales",
        "Proyecto Integrado",
    ],
}

_MANTENIMIENTO_ING = {
    **_MANTENIMIENTO,
    5: [
        "Coordinación del Mantenimiento",
        "Gestión de Recursos para el Mantenimiento",
        "Gestión de Resultados Operacionales",
    ],
    6: [
        "Gestión de Repuestos de Mantenimiento",
        "Servicios de Mantenimiento de Equipos Fijos",
        "Gestión de Riesgos del Área de Trabajo",
        "Programación del Mantenimiento",
    ],
    7: [
        "Formulación y Gestión de Proyectos",
        "Gestión de Personas",
        "Análisis de Materiales para Sistemas Mecánicos de Equipos Fijos",
        "Termofluidos para Sistemas de Equipos Fijos",
    ],
    8: [
        "Gestión de Mantenimiento y Confiabilidad Operacional",
        "Análisis de Falla para Sistemas Mecánicos de Equipos Fijos",
        "Proyecto de Título Profesional",
    ],
}

_MECATRONICA = {
    1: [
        "Mantenimiento Base Mecatrónico",
        "Medición y Verificación",
        "Lectura de Manuales e Interpretación de Planos",
    ],
    2: [
        "Mantenimiento de Motores y Generadores Eléctricos",
        "Mantenimiento de Sistemas de Transmisión Mecánica",
        # Los nombres llevan comas internas: son 2 asignaturas, no 5.
        "Mantenimiento de Medidores, Interruptores y Desconectadores",
        "Mantenimiento Tableros de Distribución, Fuerza y Control",
    ],
    3: [
        "Mantenimiento de Redes de Comunicación e Instrumentación de Campo",
        "Programación de PLC",
        "Mantenimiento de Sistemas Hidráulicos y Neumáticos",
    ],
    4: [
        "Mantenimiento de Medidores, Interruptores y Desconectadores Avanzado",
        "Mantenimiento de Sistemas de Control de Procesos",
        "Proyecto Integrado",
        "Mantenimiento de Sistemas Electrohidráulicos y Electroneumáticos",
    ],
}

_MECATRONICA_ING = {
    **_MECATRONICA,
    5: [
        "Mantenimiento de Circuitos Eléctricos y Electrónicos de Potencia",
        "Coordinación del Mantenimiento",
        "Gestión de Recursos para el Mantenimiento",
    ],
    6: [
        "Ensayos Eléctricos Armónicos",
        "Análisis de Vibraciones en Máquinas y Equipos Industriales",
        "Programación del Mantenimiento",
        "Gestión de Resultados Operacionales",
    ],
    7: [
        "Formulación y Gestión de Proyectos",
        "Gestión de Personas",
        "Análisis de Fallas en Sistemas Mecatrónicos",
        "Mantenimiento de Sistemas Robóticos",
    ],
    8: [
        "Resolución de Fallas de Sistemas Mecatrónicos",
        "Gestión de Mantenimiento y Confiabilidad Operacional",
        "Proyecto de Título Profesional",
    ],
}

_AUTOMOTRIZ = {
    1: [
        "Electricidad Aplicada a Sistemas Móviles",
        "Mecánica de Servicio Técnico",
        "Organización del Taller Mecánico",
    ],
    2: [
        "Protocolos de Seguridad en Electromovilidad",
        "Seguridad Activa del Automóvil",
        "Sistemas Eléctricos del Automóvil",
        "Sistemas de Motorización",
    ],
    3: [
        "Integración Automotriz I",
        "Conectividad y Redes del Automóvil",
        "Sistemas Electrónicos del Automóvil",
        "Sistemas de Transmisión",
    ],
    4: [
        "Integración Automotriz II",
        "Gestión Electrónica del Motor",
        "Sistemas Multiplexados de Seguridad y Confortabilidad",
        "Diagnóstico de Sistemas de Propulsión Inteligentes",
    ],
}

_AUTOMOTRIZ_ING = {
    **_AUTOMOTRIZ,
    5: [
        "Mantenibilidad Automotriz",
        "Análisis de Materiales Automotrices",
        "Sistemas de Termofluidos del Automóvil",
    ],
    6: [
        "Confiabilidad Automotriz",
        "Integración Automotriz III",
        "Análisis de Fallas en Sistemas Mecánicos",
        "Análisis de Fallas en Sistemas de Termofluidos",
    ],
    7: [
        "Evaluación de Proyectos",
        "Análisis de Garantía Automotriz",
        "Análisis Técnico Avanzado en Sistemas Automotrices",
    ],
    8: [
        "Electromovilidad Sostenible",
        "Proyecto Automotriz",
        "Soporte Automotriz Especializado",
    ],
}

# --- Catálogo ----------------------------------------------------------------
# (código, nombre, {semestre: [asignaturas]})
CATALOGO = [
    ("IMI-IMI-1", "Ingeniería en Mantenimiento Industrial Diurna", _MANTENIMIENTO_ING),
    ("IMC-IMC-1", "Ingeniería en Mecatrónica Vespertino", _MECATRONICA_ING),
    ("MI-MI1-1", "Ingeniería en Mecánica y Electromovilidad Automotriz Diurna", _AUTOMOTRIZ_ING),
    ("FMI-FMMI-1", "Técnico en Mantenimiento Industrial Diurna", _MANTENIMIENTO),
    ("FMC-FTMC-1", "Técnico en Mecatrónica Diurna", _MECATRONICA),
    ("FME-FME1-1", "Técnico en Mecánica y Electromovilidad Automotriz Diurna", _AUTOMOTRIZ),
]


def codigo_asignatura(codigo_carrera, semestre, posicion):
    """Código único y estable, p. ej. IMI-IMI-1-S3-02 (máx. 20 caracteres)."""
    return f"{codigo_carrera}-S{semestre}-{posicion:02d}"


def cargar_catalogo(Carrera, Asignatura):
    """Crea o actualiza carreras y asignaturas. Idempotente.

    Recibe las clases de modelo para poder usarse tanto desde una migración
    (modelos históricos) como desde un comando de gestión (modelos reales).
    Devuelve (carreras, asignaturas) procesadas.
    """
    total_carreras = total_asignaturas = 0
    for codigo, nombre, semestres in CATALOGO:
        carrera, _ = Carrera.objects.update_or_create(
            codigo_carrera=codigo, defaults={"nombre_carrera": nombre}
        )
        total_carreras += 1
        for semestre, asignaturas in semestres.items():
            for pos, nombre_asig in enumerate(asignaturas, start=1):
                Asignatura.objects.update_or_create(
                    codigo_asignatura=codigo_asignatura(codigo, semestre, pos),
                    defaults={
                        "nombre_asignatura": nombre_asig,
                        "id_carrera": carrera,
                        "numero_semestre": semestre,
                    },
                )
                total_asignaturas += 1
    return total_carreras, total_asignaturas
