from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from panol.importador_inventario import importar
from panol.models import Articulo, Categoria, InventarioDetalle

RUTA_POR_DEFECTO = Path(settings.BASE_DIR) / "datos" / "Inventario_de_Laboratorio-Taller_2026.xlsx"


class Command(BaseCommand):
    help = ("Carga el catálogo de herramientas desde el Excel de inventario (idempotente: "
            "volver a ejecutarlo actualiza cantidades, no duplica artículos).")

    def add_arguments(self, parser):
        parser.add_argument("archivo", nargs="?", default=str(RUTA_POR_DEFECTO))
        parser.add_argument("--todo", action="store_true",
                            help="Incluir también los equipos de talleres (por defecto solo los guardados en PAÑOL).")

    def handle(self, *args, **opts):
        ruta = Path(opts["archivo"])
        if not ruta.exists():
            raise CommandError(f"No existe el archivo: {ruta}")
        with transaction.atomic():
            r = importar(ruta, Categoria, Articulo, InventarioDetalle, todo=opts["todo"])
        self.stdout.write(self.style.SUCCESS(
            f"Importados {r['articulos']} artículos · {r['unidades_buenas']} unidades en buen estado · "
            f"{r['malas_o_reparables']} reparables/malas ({r['sin_estado']} sin estado informado)."))
        for cat, n in sorted(r["por_categoria"].items()):
            self.stdout.write(f"  - {cat}: {n}")
