# Pañol INACAP Valdivia

Sistema web Full Stack para digitalizar solicitudes, préstamos, devoluciones, inventario y mermas del Pañol/Laboratorio.

## Stack
- Backend: Django 5 + Django REST Framework
- Base de datos: PostgreSQL
- Frontend: Django Templates + Tailwind CSS CDN + JavaScript
- Roles: Alumno/Docente y Pañolero

## 1. Instalación

```bash
python -m venv venv
# Windows PowerShell
.\venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

Copia `.env.example` como `.env` y configura PostgreSQL:

```env
DB_NAME=panol_inacap
DB_USER=postgres
DB_PASSWORD=tu_clave
DB_HOST=localhost
DB_PORT=5432
DJANGO_SECRET_KEY=cambia-esta-clave
DEBUG=True
```

El proyecto usa `managed=False` para respetar las tablas existentes. **No ejecutes migraciones sobre las 11 tablas del esquema entregado.**

```bash
python manage.py runserver
```

Abre:
- Portal usuario: `/`
- Portal pañolero: `/panolero/`
- API: `/api/`

## 2. Esquema de estados

La BD existente solamente tiene E/D/P en `detalle_prestamo`. Por eso la aplicación usa una capa de estados de interfaz:

- Solicitud nueva: `firma_panolero = PENDIENTE`
- Aprobada/lista para retirar: `firma_panolero = APROBADO`
- Entregada: detalle `E`
- En uso/pendiente de devolución: detalle `P`
- Devuelta: detalle `D`

Esto permite ofrecer el flujo solicitado sin alterar el ENUM existente. En una segunda versión, lo ideal es agregar `estado_solicitud` a `solicitudes_prestamo` para tener estados explícitos.

## 3. Importante para producción

El acceso por RUT incluido es un modo demostrativo. Para una implementación institucional real debe sustituirse por SSO/credenciales institucionales o un proveedor de identidad.

## 4. Estructura

```text
panol_inacap/
├── manage.py
├── requirements.txt
├── .env.example
├── config/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── panol/
│   ├── models.py
│   ├── urls.py
│   ├── views.py
│   ├── api.py
│   └── serializers.py
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── usuario/
│   │   ├── dashboard.html
│   │   ├── nueva_solicitud.html
│   │   └── prestamos.html
│   └── panolero/
│       ├── dashboard.html
│       ├── prestamos.html
│       ├── meson.html
│       ├── inventario.html
│       └── mermas.html
└── static/js/
    ├── app.js
    ├── usuario.js
    └── panolero.js
```

## Datos académicos de la solicitud (carrera → semestre → asignatura)

El formulario de nueva solicitud pide **Carrera**, **Semestre** y **Asignatura** (obligatorios, en cascada),
**Sección** (opcional) y **Profesor o docente** (obligatorio). Todo queda guardado en `solicitudes_prestamo`
(`id_carrera`, `semestre`, `id_asignatura`, `seccion`, `nombre_docente`).

- Migración `0002_estructura_academica`: agrega `asignaturas.id_carrera`, `asignaturas.numero_semestre`,
  `solicitudes_prestamo.id_carrera` y `solicitudes_prestamo.semestre`; `seccion` pasa a ser opcional.
- Migración `0003_cargar_catalogo_academico`: carga las 6 carreras y sus asignaturas (`panol/catalogo_academico.py`).
- Para recargar/actualizar el catálogo sin migrar: `python manage.py cargar_catalogo` (idempotente).
- API: `GET /api/academico/` devuelve el árbol carrera → semestres → asignaturas. El backend valida que la
  asignatura pertenezca a la carrera y semestre elegidos.

## Catálogo de herramientas desde el Excel de inventario

```bash
python manage.py importar_inventario            # usa datos/Inventario_de_Laboratorio-Taller_2026.xlsx
python manage.py importar_inventario otro.xlsx  # o cualquier archivo con el mismo formato
python manage.py importar_inventario --todo     # incluye también equipos de talleres (no solo PAÑOL)
```

- **Insumos (2)** → herramientas manuales del pañol (cantidad existente y estándar necesaria).
- **Equipos** → instrumentos con código PeopleSoft guardados en PAÑOL. Cada fila es una unidad, así que se
  agrupan por nombre y se cuentan por estado (Bueno / Reparable / Malo); los códigos quedan en la especificación.
- Es idempotente: ejecutarlo de nuevo actualiza cantidades, no duplica artículos.
- Los valores en UF/CLP del Excel no se importan (la columna dice UF pero los montos parecen pesos).
- La disponibilidad descuenta los préstamos en estado E (entregado) y P (pendiente de devolución).
