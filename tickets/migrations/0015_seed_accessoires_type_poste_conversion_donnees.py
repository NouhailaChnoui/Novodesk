from django.db import migrations


def convertir_anciennes_valeurs(apps, schema_editor):
    Ticket = apps.get_model("tickets", "Ticket")
    Materiel = apps.get_model("tickets", "Materiel")
    TypePoste = apps.get_model("tickets", "TypePoste")

    # Les tickets "Ouvert" (statut supprimé) deviennent "En cours" : ils ne
    # sont pas encore fermés, et le statut "En cours" couvre désormais aussi
    # bien les tickets non pris en charge que ceux en cours de traitement.
    Ticket.objects.filter(statut="ouvert").update(statut="en_cours")

    # L'ancienne clé "en_maintenance" devient "en_reparation".
    Materiel.objects.filter(etat="en_maintenance").update(etat="en_reparation")

    # Les accessoires (GSM, N° Orange, Téléphone Fixe, Carte SIM) deviennent
    # des types de matériel à part entière, gérés comme n'importe quel autre
    # matériel (Modem, Routeur, Switch étaient déjà présents).
    for nom in ["GSM", "N° Orange", "Téléphone Fixe", "Carte SIM", "Téléphone IP"]:
        TypePoste.objects.get_or_create(nom=nom)


def revenir_en_arriere(apps, schema_editor):
    Materiel = apps.get_model("tickets", "Materiel")
    TypePoste = apps.get_model("tickets", "TypePoste")
    Materiel.objects.filter(etat="en_reparation").update(etat="en_maintenance")
    TypePoste.objects.filter(
        nom__in=["GSM", "N° Orange", "Téléphone Fixe", "Carte SIM", "Téléphone IP"]
    ).delete()
    # NOTE : la conversion "en_cours" -> "ouvert" n'est volontairement pas
    # inversée (le statut "Ouvert" n'existe plus dans le modèle applicatif).


class Migration(migrations.Migration):

    dependencies = [
        ("tickets", "0014_maintenance_materiel_multiple_ticket_statuts"),
    ]

    operations = [
        migrations.RunPython(convertir_anciennes_valeurs, revenir_en_arriere),
    ]
