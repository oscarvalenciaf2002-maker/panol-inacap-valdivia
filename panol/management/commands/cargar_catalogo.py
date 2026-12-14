from django.core.management.base import BaseCommand

from panol.catalogo_academico import cargar_catalogo
from panol.models import Asignatura, Carrera


class Command(BaseCommand):
    help = "Carga o actualiza el catálogo de carreras, semestres y asignaturas (idempotente)."

    def handle(self, *args, **options):
        carreras, asignaturas = cargar_catalogo(Carrera, Asignatura)
        self.stdout.write(self.style.SUCCESS(
            f"Catálogo cargado: {carreras} carreras, {asignaturas} asignaturas."
        ))
