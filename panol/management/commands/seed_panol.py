from decimal import Decimal
from django.core.management.base import BaseCommand
from django.db import transaction
from panol.models import Articulo, Categoria, InventarioDetalle


DATOS_INICIALES = [
    {
        "categoria": "Mecánica",
        "codigo_peoplesoft": "MEC-001",
        "nombre_articulo": "Llave de torque 1/2\"",
        "especificacion_tecnica": "Rango 20-210 Nm, encastre cuadrado 1/2 pulgada",
        "lugar_almacenamiento": "Estante A1",
        "cantidad_existente": 10,
        "cantidad_estandar_necesaria": 12,
        "cantidad_bueno": 8,
        "cantidad_reparable": 1,
        "cantidad_malo": 1,
        "valor_unitario": Decimal("85000.00"),
    },
    {
        "categoria": "Mecánica",
        "codigo_peoplesoft": "MEC-002",
        "nombre_articulo": "Calibrador pie de metro digital",
        "especificacion_tecnica": "Rango 0-150 mm, resolución 0.01 mm, acero inoxidable",
        "lugar_almacenamiento": "Estante A2",
        "cantidad_existente": 15,
        "cantidad_estandar_necesaria": 15,
        "cantidad_bueno": 14,
        "cantidad_reparable": 1,
        "cantidad_malo": 0,
        "valor_unitario": Decimal("32000.00"),
    },
    {
        "categoria": "Mecatrónica",
        "codigo_peoplesoft": "MT-001",
        "nombre_articulo": "Multímetro digital True RMS",
        "especificacion_tecnica": "CAT III 600V, medición de voltaje, corriente, resistencia y continuidad",
        "lugar_almacenamiento": "Gabinete B1",
        "cantidad_existente": 20,
        "cantidad_estandar_necesaria": 20,
        "cantidad_bueno": 18,
        "cantidad_reparable": 1,
        "cantidad_malo": 1,
        "valor_unitario": Decimal("45000.00"),
    },
    {
        "categoria": "Mecatrónica",
        "codigo_peoplesoft": "MT-002",
        "nombre_articulo": "Fuente de poder DC regulable",
        "especificacion_tecnica": "0-30V / 0-5A, doble pantalla digital, protección contra sobrecarga",
        "lugar_almacenamiento": "Gabinete B2",
        "cantidad_existente": 8,
        "cantidad_estandar_necesaria": 10,
        "cantidad_bueno": 7,
        "cantidad_reparable": 1,
        "cantidad_malo": 0,
        "valor_unitario": Decimal("120000.00"),
    },
    {
        "categoria": "Electromovilidad",
        "codigo_peoplesoft": "EM-001",
        "nombre_articulo": "Guantes dieléctricos clase 0 (1000V)",
        "especificacion_tecnica": "Aislación hasta 1000V AC / 1500V DC, talla 9",
        "lugar_almacenamiento": "Vitrina C1",
        "cantidad_existente": 12,
        "cantidad_estandar_necesaria": 12,
        "cantidad_bueno": 12,
        "cantidad_reparable": 0,
        "cantidad_malo": 0,
        "valor_unitario": Decimal("68000.00"),
    },
    {
        "categoria": "Electromovilidad",
        "codigo_peoplesoft": "EM-002",
        "nombre_articulo": "Pinza amperimétrica DC/AC",
        "especificacion_tecnica": "Medición de corriente continua y alterna hasta 600A sin contacto",
        "lugar_almacenamiento": "Vitrina C2",
        "cantidad_existente": 6,
        "cantidad_estandar_necesaria": 8,
        "cantidad_bueno": 5,
        "cantidad_reparable": 0,
        "cantidad_malo": 1,
        "valor_unitario": Decimal("95000.00"),
    },
]


class Command(BaseCommand):
    help = "Carga categorías, artículos e inventario inicial del pañol de forma idempotente."

    @transaction.atomic
    def handle(self, *args, **options):
        articulos_creados = 0
        for item in DATOS_INICIALES:
            categoria, _ = Categoria.objects.get_or_create(
                nombre_categoria=item["categoria"]
            )
            articulo, created = Articulo.objects.get_or_create(
                nombre_articulo=item["nombre_articulo"],
                defaults={
                    "id_categoria": categoria,
                    "codigo_peoplesoft": item["codigo_peoplesoft"],
                    "especificacion_tecnica": item["especificacion_tecnica"],
                    "lugar_almacenamiento": item["lugar_almacenamiento"],
                },
            )
            if not created:
                articulo.id_categoria = categoria
                articulo.codigo_peoplesoft = item["codigo_peoplesoft"]
                articulo.especificacion_tecnica = item["especificacion_tecnica"]
                articulo.lugar_almacenamiento = item["lugar_almacenamiento"]
                articulo.save()
            else:
                articulos_creados += 1

            valor_total = item["valor_unitario"] * item["cantidad_existente"]
            InventarioDetalle.objects.update_or_create(
                id_articulo=articulo,
                defaults={
                    "cantidad_existente": item["cantidad_existente"],
                    "cantidad_estandar_necesaria": item["cantidad_estandar_necesaria"],
                    "cantidad_bueno": item["cantidad_bueno"],
                    "cantidad_reparable": item["cantidad_reparable"],
                    "cantidad_malo": item["cantidad_malo"],
                    "valor_unitario": item["valor_unitario"],
                    "valor_total": valor_total,
                    "observaciones": "Carga inicial de inventario",
                },
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Carga completada. Artículos nuevos creados: {articulos_creados}. Total en catálogo: {Articulo.objects.count()}."
            )
        )