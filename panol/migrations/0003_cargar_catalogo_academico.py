from django.db import migrations

from panol.catalogo_academico import cargar_catalogo


def cargar(apps, schema_editor):
    cargar_catalogo(apps.get_model("panol", "Carrera"), apps.get_model("panol", "Asignatura"))


class Migration(migrations.Migration):

    dependencies = [
        ("panol", "0002_estructura_academica"),
    ]

    operations = [
        # Sin reversa: no se borran carreras/asignaturas que ya pudieran
        # tener solicitudes asociadas.
        migrations.RunPython(cargar, migrations.RunPython.noop),
    ]
