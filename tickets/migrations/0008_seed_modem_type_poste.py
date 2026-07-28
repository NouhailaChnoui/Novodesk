from django.db import migrations


def ajouter_modem(apps, schema_editor):
    TypePoste = apps.get_model("tickets", "TypePoste")
    for nom in ["Modem", "Routeur", "Switch"]:
        TypePoste.objects.get_or_create(nom=nom)


def retirer_modem(apps, schema_editor):
    TypePoste = apps.get_model("tickets", "TypePoste")
    TypePoste.objects.filter(nom__in=["Modem", "Routeur", "Switch"]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("tickets", "0007_materiel_puce_telephonique_materiel_secteur"),
    ]

    operations = [
        migrations.RunPython(ajouter_modem, retirer_modem),
    ]
