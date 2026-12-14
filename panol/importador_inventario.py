"""Importa el Excel "Inventario de Laboratorio/Taller" al catálogo de herramientas.

Hojas usadas
- "Insumos (2)": herramientas manuales del pañol (cantidades numéricas).
- "Equipos": instrumentos con código PeopleSoft. Por defecto solo los guardados en
  PAÑOL (lo que realmente se presta); con todo=True entran también los talleres.

En "Equipos" cada fila es una unidad y el estado viene como TEXTO ("Bueno", "Mala",
"Reparable"), por eso se agrupan las unidades por nombre y se cuentan por estado.
"""
import re
from collections import OrderedDict

import openpyxl

HOJA_EQUIPOS = "Equipos"
HOJA_INSUMOS = "Insumos (2)"

# Primera regla que coincida define la categoría (sobre el nombre en minúsculas).
CATEGORIAS = [
    ("Medición y verificación", r"micr[oó]metro|calibr|pie de metro|comparador|reloj|escuadra|compas|regla|transportador|goni[oó]metro|filler|galga|nivel|man[oó]metro|term[oó]metro|tac[oó]metro|torqu[ií]metro|dinam[oó]metro|altimetro|cinta m|medidor|durometro|dur[oó]metro|tac[eé]metro|megger|watmetro|vatimetro|profundimetro|flujometro|dosimetro|balanza|tensiometro|analizador|probador|compresimetro|medicion|medici[oó]n"),
    ("Instrumentos eléctricos y electrónicos", r"amper|mult[ií]metro|tester|oscilosc|fuente de alim|generador de funciones|meg[oó]hmetro|c[aá]utin|cautin|pelacable|caim[aá]n|lampara estrobosc|l[aá]mpara estrobosc|pinza amperim|scanner|simulador|generador de se[nñ]ales|variador"),
    ("Llaves y dados", r"llave|dado|barrote|torque|allen|desconector|trav?ador"),
    ("Alicates y corte", r"alicate|pinza|sacabocado|tenaza|cizalla|serrucho|marco sierra|sierra|cortador|tijera|lima"),
    ("Extractores y desmontaje", r"extractor|saca |desmontador|removedor|barretilla|estetoscopio"),
    ("Golpe y percusión", r"martill|maceta|cincel|punz|botador|letras de golpe|numeros de golpe|n[uú]meros de golpe"),
    ("Atornilladores", r"atornill|destornill"),
]
CAT_INSUMOS = "Otras herramientas"
CAT_EQUIPOS = "Otros equipos"


def _txt(v):
    return re.sub(r"\s+", " ", str(v)).strip() if v is not None else ""


def _nombre(v):
    n = _txt(v)
    if n.isupper():
        n = n.capitalize()
    return n[:255]


def _num(v, defecto=0):
    try:
        return int(round(float(v)))
    except (TypeError, ValueError):
        return defecto


def categoria_de(nombre, por_defecto):
    n = nombre.lower()
    for cat, patron in CATEGORIAS:
        if re.search(patron, n):
            return cat
    return por_defecto


def _estado_equipo(bueno, reparable, malo):
    b = _txt(bueno).lower()
    if _txt(malo) or b.startswith("mal"):
        return "malo"
    if _txt(reparable):
        return "reparable"
    if b.startswith("buen"):
        return "bueno"
    return "sin_estado"


def leer_equipos(ws, todo=False):
    grupos = OrderedDict()
    for fila in ws.iter_rows(min_row=6, max_col=16, values_only=True):
        cod, equipo, espec, _c, _a, lugar, total, necesaria, _ca, _br, b, r, m, *_resto, obs = fila
        if not _txt(equipo):
            continue
        lugar = _txt(lugar)
        if not todo and lugar.upper() != "PAÑOL":
            continue
        nombre = _nombre(equipo)
        g = grupos.setdefault(nombre.lower(), {
            "nombre": nombre, "codigos": [], "especs": [], "lugar": lugar or "PAÑOL",
            "existente": 0, "estandar": 0, "bueno": 0, "reparable": 0, "malo": 0, "sin_estado": 0,
        })
        cant = _num(total, 1) or 1
        g["existente"] += cant
        g["estandar"] += _num(necesaria, 0)
        g[_estado_equipo(b, r, m)] += cant
        if _txt(cod) and _txt(cod) not in g["codigos"]:
            g["codigos"].append(_txt(cod))
        e = _txt(espec)
        if e and e not in g["especs"]:
            g["especs"].append(e)
    return list(grupos.values())


def leer_insumos(ws):
    grupos = OrderedDict()
    for fila in ws.iter_rows(min_row=6, max_col=7, values_only=True):
        insumo, espec, lugar, existente, necesaria, _brecha, obs = fila
        if not _txt(insumo):
            continue
        espec, obs = _txt(espec), _txt(obs)
        nombre = _nombre(insumo)
        if espec:
            nombre = f"{nombre} ({espec})"[:255]
        cant = _num(existente, 0)
        g = grupos.setdefault(nombre.lower(), {
            "nombre": nombre, "especs": [espec] if espec else [], "lugar": _txt(lugar) or "Sala Pañol",
            "existente": 0, "estandar": 0, "bueno": 0, "reparable": 0, "malo": 0, "obs": [],
        })
        g["existente"] += cant
        g["estandar"] += _num(necesaria, 0)
        # Solo se marca como malo cuando la observación lo dice sin ambigüedad.
        if re.fullmatch(r"(mala|mal estado|malo)", obs.lower()):
            g["malo"] += cant
        else:
            g["bueno"] += cant
        if obs and obs not in g["obs"]:
            g["obs"].append(obs)
    return list(grupos.values())


def _lugar(l):
    l = _txt(l)
    return re.sub(r"(?i)^sala ?pañol$", "Sala Pañol", l) if l else l


def importar(ruta, Categoria, Articulo, InventarioDetalle, todo=False):
    wb = openpyxl.load_workbook(ruta, data_only=True, read_only=True)
    equipos = leer_equipos(wb[HOJA_EQUIPOS], todo=todo)
    insumos = leer_insumos(wb[HOJA_INSUMOS])

    registros, usados = [], set()

    def agregar(item, defecto):
        nombre = item["nombre"]
        if nombre.lower() in usados:
            nombre = f"{nombre} ({'equipo' if defecto == CAT_EQUIPOS else 'herramienta'})"
        usados.add(nombre.lower())
        registros.append((nombre, categoria_de(nombre, defecto), item))

    for it in insumos:
        agregar(it, CAT_INSUMOS)
    for it in equipos:
        agregar(it, CAT_EQUIPOS)

    cats = {}
    resumen = {"articulos": 0, "unidades_buenas": 0, "malas_o_reparables": 0,
               "sin_estado": 0, "por_categoria": {}}
    for nombre, cat, it in registros:
        if cat not in cats:
            cats[cat], _ = Categoria.objects.get_or_create(nombre_categoria=cat)
        espec = "; ".join(it["especs"])
        if it.get("codigos"):
            espec = (espec + "\n" if espec else "") + "Códigos PeopleSoft: " + ", ".join(it["codigos"])
        art, _ = Articulo.objects.update_or_create(
            nombre_articulo=nombre,
            defaults=dict(
                id_categoria=cats[cat],
                codigo_peoplesoft=(it["codigos"][0] if it.get("codigos") else None),
                especificacion_tecnica=espec or None,
                lugar_almacenamiento=_lugar(it["lugar"]) or None,
            ),
        )
        # Equipos sin estado informado no se prestan: se dejan como reparables (a revisar).
        sin = it.get("sin_estado", 0)
        InventarioDetalle.objects.update_or_create(
            id_articulo=art,
            defaults=dict(
                cantidad_existente=it["existente"],
                cantidad_estandar_necesaria=it["estandar"],
                cantidad_bueno=it["bueno"],
                cantidad_reparable=it["reparable"] + sin,
                cantidad_malo=it["malo"],
                observaciones=("; ".join(it["obs"]) if it.get("obs") else None),
            ),
        )
        resumen["articulos"] += 1
        resumen["unidades_buenas"] += it["bueno"]
        resumen["malas_o_reparables"] += it["reparable"] + it["malo"] + sin
        resumen["sin_estado"] += sin
        resumen["por_categoria"][cat] = resumen["por_categoria"].get(cat, 0) + 1
    return resumen
