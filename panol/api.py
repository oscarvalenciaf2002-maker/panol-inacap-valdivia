import json

from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.db import transaction, connection
from django.db.models import Sum
from django.utils import timezone
from .models import (
    Usuario, Articulo, Categoria, Carrera, Asignatura, SolicitudPrestamo,
    DetallePrestamo, InventarioDetalle, Merma, ArticuloAsignatura
)

def uid(request):
    return request.session.get("usuario_id")

def datos_academicos(s):
    """Datos académicos de una solicitud (tolera solicitudes antiguas sin carrera)."""
    a = s.id_asignatura
    carrera = s.id_carrera or a.id_carrera
    semestre = s.semestre or a.numero_semestre
    return {
        "carrera": carrera.nombre_carrera if carrera else "",
        "codigo_carrera": carrera.codigo_carrera if carrera else "",
        "semestre": semestre,
        "asignatura": a.nombre_asignatura,
        "seccion": s.seccion or "",
        "docente": s.nombre_docente,
    }

def dashboard_api(request):
    activos = DetallePrestamo.objects.filter(estado_prestamo="P").count()
    entregados = DetallePrestamo.objects.filter(
        estado_prestamo="D", fecha_devolucion__date=timezone.localdate()
    ).count()
    mermas = Merma.objects.count()
    fuera = InventarioDetalle.objects.filter(cantidad_bueno__lte=0).count()

    ultimas = SolicitudPrestamo.objects.select_related("id_usuario", "id_asignatura__id_carrera", "id_carrera").order_by("-fecha_solicitud")[:5]
    rows = [{
        "id": x.id_solicitud,
        "solicitante": f"{x.id_usuario.nombre} {x.id_usuario.apellido_paterno}",
        **datos_academicos(x),
        "fecha": x.fecha_solicitud.strftime("%d/%m/%Y %H:%M"),
        "estado": "APROBADO" if x.firma_panolero == "APROBADO" else "PENDIENTE"
    } for x in ultimas]

    return JsonResponse({
        "activos": activos,
        "devueltos_hoy": entregados,
        "mermas": mermas,
        "fuera_stock": fuera,
        "ultimas": rows
    })

ESTADOS_EN_USO = ("E", "P")  # Entregado / Pendiente de devolución: la herramienta no está en el pañol

def prestado_por_articulo(ids=None):
    qs = DetallePrestamo.objects.filter(estado_prestamo__in=ESTADOS_EN_USO)
    if ids is not None:
        qs = qs.filter(id_articulo_id__in=ids)
    return {r["id_articulo_id"]: r["total"] for r in qs.values("id_articulo_id").annotate(total=Sum("cantidad"))}

def catalogo_api(request):
    q = request.GET.get("q", "").strip()
    categoria = request.GET.get("categoria", "").strip()
    qs = Articulo.objects.select_related("id_categoria", "inventariodetalle").order_by("nombre_articulo")
    if q:
        qs = qs.filter(nombre_articulo__icontains=q)
    if categoria.isdigit():
        qs = qs.filter(id_categoria_id=int(categoria))
    en_uso = prestado_por_articulo()
    data = []
    for a in qs:
        inv = getattr(a, "inventariodetalle", None)
        bueno = inv.cantidad_bueno if inv else 0
        data.append({
            "id": a.id_articulo,
            "codigo": a.codigo_peoplesoft or "",
            "nombre": a.nombre_articulo,
            "categoria": a.id_categoria.nombre_categoria,
            "id_categoria": a.id_categoria_id,
            "lugar": a.lugar_almacenamiento or "",
            "stock": inv.cantidad_existente if inv else 0,
            "bueno": bueno,
            "reparable": inv.cantidad_reparable if inv else 0,
            "malo": inv.cantidad_malo if inv else 0,
            "disponible": max(bueno - en_uso.get(a.id_articulo, 0), 0),
        })
    return JsonResponse({"items": data, "categorias": list(Categoria.objects.order_by("nombre_categoria").values("id_categoria","nombre_categoria"))})

def academico_api(request):
    """Árbol carrera -> semestres -> asignaturas para los selectores en cascada."""
    carreras = Carrera.objects.prefetch_related("asignaturas").order_by("nombre_carrera")
    data = []
    for c in carreras:
        por_semestre = {}
        for a in c.asignaturas.all():
            if a.numero_semestre is None:
                continue
            por_semestre.setdefault(a.numero_semestre, []).append(a)
        if not por_semestre:
            continue
        data.append({
            "id": c.id_carrera,
            "codigo": c.codigo_carrera,
            "nombre": c.nombre_carrera,
            "semestres": [{
                "numero": n,
                "asignaturas": [
                    {"id": a.id_asignatura, "codigo": a.codigo_asignatura, "nombre": a.nombre_asignatura}
                    for a in sorted(asigs, key=lambda x: x.codigo_asignatura)
                ],
            } for n, asigs in sorted(por_semestre.items())],
        })
    return JsonResponse({"carreras": data})

def asignaturas_api(request):
    return JsonResponse({"items": list(Asignatura.objects.values("id_asignatura","codigo_asignatura","nombre_asignatura").order_by("nombre_asignatura"))})

@require_http_methods(["GET","POST"])
def solicitudes_api(request):
    if request.method == "GET":
        qs = SolicitudPrestamo.objects.select_related("id_usuario","id_asignatura__id_carrera","id_carrera").order_by("-fecha_solicitud")
        if request.session.get("usuario_id"):
            qs = qs.filter(id_usuario_id=request.session["usuario_id"])
        data=[]
        for s in qs:
            detalles = DetallePrestamo.objects.filter(id_solicitud=s).select_related("id_articulo")
            data.append({
                "id": s.id_solicitud,
                "fecha": s.fecha_solicitud.strftime("%d/%m/%Y %H:%M"),
                **datos_academicos(s),
                "estado_solicitud": "LISTO PARA RETIRAR" if s.firma_panolero=="APROBADO" else "PENDIENTE DE APROBACIÓN",
                "items": [{"id":d.id_articulo_id,"nombre":d.id_articulo.nombre_articulo,"cantidad":d.cantidad,"estado":d.estado_prestamo} for d in detalles]
            })
        return JsonResponse({"items":data})

    try:
        body = json.loads(request.body or "{}")
    except ValueError:
        return JsonResponse({"error": "Solicitud inválida."}, status=400)
    usuario_id = uid(request)
    if not usuario_id:
        return JsonResponse({"error":"Sesión requerida"}, status=401)

    items = body.get("items", [])
    if not items or len(items) > 10:
        return JsonResponse({"error":"La solicitud debe tener entre 1 y 10 ítems."}, status=400)

    # --- Datos académicos: carrera, semestre y asignatura obligatorios y consistentes
    def _entero(valor):
        try:
            return int(valor)
        except (TypeError, ValueError):
            return None

    id_carrera = _entero(body.get("id_carrera"))
    semestre = _entero(body.get("semestre"))
    id_asignatura = _entero(body.get("id_asignatura"))
    if not id_carrera:
        return JsonResponse({"error": "Selecciona la carrera."}, status=400)
    if not semestre:
        return JsonResponse({"error": "Selecciona el semestre."}, status=400)
    if not id_asignatura:
        return JsonResponse({"error": "Selecciona la asignatura."}, status=400)

    asignatura = Asignatura.objects.filter(pk=id_asignatura).first()
    if (not asignatura or asignatura.id_carrera_id != id_carrera
            or asignatura.numero_semestre != semestre):
        return JsonResponse(
            {"error": "La asignatura no corresponde a la carrera y semestre seleccionados."},
            status=400,
        )

    docente = str(body.get("nombre_docente") or "").strip()
    if not docente:
        return JsonResponse({"error": "Indica el profesor o docente."}, status=400)
    if len(docente) > 150:
        return JsonResponse({"error": "El nombre del docente es demasiado largo (máx. 150)."}, status=400)

    seccion = str(body.get("seccion") or "").strip()  # opcional
    if len(seccion) > 20:
        return JsonResponse({"error": "La sección admite hasta 20 caracteres."}, status=400)

    try:
        with transaction.atomic():
            solicitud = SolicitudPrestamo.objects.create(
                id_usuario_id=usuario_id,
                id_carrera_id=id_carrera,
                semestre=semestre,
                id_asignatura=asignatura,
                seccion=seccion,
                nombre_docente=docente,
                fecha_solicitud=timezone.now(),
                firma_solicitante=bool(body.get("firma_solicitante", True)),
                firma_panolero="PENDIENTE",
            )
            for item in items:
                art = Articulo.objects.get(pk=int(item["id_articulo"]))
                cantidad = int(item["cantidad"])
                if cantidad < 1: raise ValueError("Cantidad inválida")
                inv = InventarioDetalle.objects.select_for_update().filter(pk=art.id_articulo).first()
                en_uso = prestado_por_articulo([art.id_articulo]).get(art.id_articulo, 0)
                if not inv or inv.cantidad_bueno - en_uso < cantidad:
                    raise ValueError(f"Stock insuficiente para {art.nombre_articulo}")
                DetallePrestamo.objects.create(
                    id_solicitud=solicitud,
                    id_articulo=art,
                    cantidad=cantidad,
                    estado_prestamo="E"
                )
    except Articulo.DoesNotExist:
        return JsonResponse({"error": "Una de las herramientas ya no existe."}, status=400)
    except (ValueError, KeyError, TypeError) as exc:
        return JsonResponse({"error": str(exc) or "Datos de la solicitud inválidos."}, status=400)
    return JsonResponse({"ok":True,"id_solicitud":solicitud.id_solicitud}, status=201)

@require_http_methods(["POST"])
def aprobar_solicitud_api(request, pk):
    if not request.session.get("usuario_id"):
        return JsonResponse({"error":"Sesión requerida"}, status=401)
    with transaction.atomic():
        s = SolicitudPrestamo.objects.get(pk=pk)
        s.firma_panolero = "APROBADO"
        s.save(update_fields=["firma_panolero"])
    return JsonResponse({"ok":True})

@require_http_methods(["GET","POST"])
def prestamos_api(request):
    qs = DetallePrestamo.objects.select_related("id_solicitud__id_usuario","id_solicitud__id_carrera","id_solicitud__id_asignatura__id_carrera","id_articulo").order_by("-id_detalle_prestamo")
    if request.method=="GET":
        data=[]
        for d in qs:
            data.append({
                "id":d.id_detalle_prestamo,
                "solicitud":d.id_solicitud_id,
                "solicitante":f"{d.id_solicitud.id_usuario.nombre} {d.id_solicitud.id_usuario.apellido_paterno}",
                "articulo":d.id_articulo.nombre_articulo,
                "cantidad":d.cantidad,
                "estado":d.estado_prestamo,
                "academico":datos_academicos(d.id_solicitud),
                "fecha_devolucion":d.fecha_devolucion.strftime("%d/%m/%Y %H:%M") if d.fecha_devolucion else None
            })
        return JsonResponse({"items":data})

@require_http_methods(["POST"])
def devolucion_api(request, pk):
    import json
    body=json.loads(request.body or "{}")
    with transaction.atomic():
        d=DetallePrestamo.objects.get(pk=pk)
        d.estado_prestamo="D"
        d.fecha_devolucion=timezone.now()
        d.vbo_panol=body.get("vbo_panol") or "Pañolero"
        d.save(update_fields=["estado_prestamo","fecha_devolucion","vbo_panol"])
        obs=body.get("observaciones","").strip()
        if obs:
            inv=InventarioDetalle.objects.filter(pk=d.id_articulo_id).first()
            if inv:
                inv.observaciones=obs
                inv.save(update_fields=["observaciones"])
    return JsonResponse({"ok":True})

@require_http_methods(["GET","POST"])
def mermas_api(request):
    if request.method=="GET":
        qs=Merma.objects.select_related("id_articulo").order_by("-id_merma")
        return JsonResponse({"items":[{
            "id":m.id_merma,"articulo":m.id_articulo.nombre_articulo,
            "periodo":m.periodo_academico,"tipo":m.tipo_merma,
            "cantidad":m.cantidad,"observaciones":m.observaciones or ""
        } for m in qs]})

    import json
    b=json.loads(request.body or "{}")
    m=Merma.objects.create(
        id_articulo_id=int(b["id_articulo"]),
        periodo_academico=b["periodo_academico"],
        marca=b.get("marca",""),
        modelo_serie=b.get("modelo_serie",""),
        tipo_merma=b["tipo_merma"],
        cantidad=int(b.get("cantidad",1)),
        observaciones=b.get("observaciones","")
    )
    return JsonResponse({"ok":True,"id":m.id_merma}, status=201)
