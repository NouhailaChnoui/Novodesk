import secrets
import string

from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import (
    User, Ticket, Categorie, Commentaire, Notification, HistoriqueTicket,
    Departement, Materiel, HistoriqueMateriel, TypePoste, SystemeExploitation,
    DepartUtilisateur, MaterielRetourDepart, HistoriqueMaintenance,
)


def generer_mot_de_passe(longueur=10):
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(longueur))


class DepartementSerializer(serializers.ModelSerializer):
    nb_membres = serializers.SerializerMethodField()

    class Meta:
        model = Departement
        fields = [
            "id", "nom", "telephone_local", "description",
            "nb_membres", "created_at", "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]

    def get_nb_membres(self, obj):
        return obj.membres.count()


class DepartementLightSerializer(serializers.ModelSerializer):

    class Meta:
        model = Departement
        fields = ["id", "nom", "telephone_local"]


class UserSerializer(serializers.ModelSerializer):

    departement = DepartementLightSerializer(read_only=True)
    departement_id = serializers.PrimaryKeyRelatedField(
        queryset=Departement.objects.all(),
        source="departement",
        write_only=True,
        required=False,
        allow_null=True,
    )
    responsable_nom = serializers.CharField(source="responsable.nom_complet", read_only=True)
    responsable_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        source="responsable",
        write_only=True,
        required=False,
        allow_null=True,
    )

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "role",
            "telephone",
            "departement",
            "departement_id",
            "avatar",
            "is_active",
            "est_responsable",
            "responsable",
            "responsable_nom",
            "responsable_id",
            "doit_changer_mot_de_passe",
            "created_at",
        ]
        read_only_fields = ["created_at", "doit_changer_mot_de_passe"]


class ProfilSerializer(serializers.ModelSerializer):

    departement = DepartementLightSerializer(read_only=True)

    class Meta:
        model = User
        fields = [
            "id", "username", "email", "first_name", "last_name",
            "role", "telephone", "departement", "avatar", "created_at",
        ]
        read_only_fields = [
            "id", "username", "first_name", "last_name",
            "role", "departement", "created_at",
        ]


class UserCreateSerializer(serializers.ModelSerializer):

    password = serializers.CharField(
        write_only=True, required=False, allow_blank=True, min_length=8
    )

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "password",
            "first_name",
            "last_name",
            "role",
            "telephone",
            "departement",
            "is_active",
            "est_responsable",
            "responsable",
        ]

    def validate_password(self, value):
        if value:
            validate_password(value)
        return value

    def create(self, validated_data):
        password = validated_data.pop("password", "") or generer_mot_de_passe()
        user = User(**validated_data)
        user.set_password(password)

        user.doit_changer_mot_de_passe = True
        user.save()
        user.mot_de_passe_genere = password
        return user


class CategorieSerializer(serializers.ModelSerializer):
    tickets_count = serializers.SerializerMethodField()

    class Meta:
        model = Categorie
        fields = ["id", "nom", "description", "tickets_count", "created_at"]

    def get_tickets_count(self, obj):
        return obj.tickets.count()


class CommentaireSerializer(serializers.ModelSerializer):
    auteur = UserSerializer(read_only=True)

    class Meta:
        model = Commentaire
        fields = ["id", "ticket", "auteur", "contenu", "created_at"]
        read_only_fields = ["auteur", "created_at"]


class HistoriqueSerializer(serializers.ModelSerializer):
    auteur = UserSerializer(read_only=True)

    class Meta:
        model = HistoriqueTicket
        fields = [
            "id",
            "auteur",
            "action",
            "ancien_statut",
            "nouveau_statut",
            "created_at",
        ]


class TicketSerializer(serializers.ModelSerializer):
    createur = UserSerializer(read_only=True)
    technicien = UserSerializer(read_only=True)
    technicien_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role="technicien"),
        source="technicien",
        write_only=True,
        required=False,
        allow_null=True,
    )
    categorie = CategorieSerializer(read_only=True)
    categorie_id = serializers.PrimaryKeyRelatedField(
        queryset=Categorie.objects.all(),
        source="categorie",
        write_only=True,
        required=False,
        allow_null=True,
    )
    commentaires = CommentaireSerializer(many=True, read_only=True)
    historique = HistoriqueSerializer(many=True, read_only=True)

    class Meta:
        model = Ticket
        fields = [
            "id",
            "titre",
            "description",
            "priorite",
            "statut",
            "categorie",
            "categorie_id",
            "createur",
            "technicien",
            "technicien_id",
            "fichier_joint",
            "validation_demandee",
            "validation_demandee_le",
            "created_at",
            "updated_at",
            "ferme_le",
            "commentaires",
            "historique",
        ]
        read_only_fields = [
            "createur", "created_at", "updated_at", "ferme_le",
            "validation_demandee", "validation_demandee_le",
        ]


class TicketListSerializer(serializers.ModelSerializer):
    createur_nom = serializers.SerializerMethodField()
    technicien_nom = serializers.SerializerMethodField()
    categorie_nom = serializers.SerializerMethodField()

    class Meta:
        model = Ticket
        fields = [
            "id",
            "titre",
            "priorite",
            "statut",
            "validation_demandee",
            "createur_nom",
            "technicien_nom",
            "categorie_nom",
            "created_at",
            "updated_at",
            "ferme_le",
        ]

    def get_createur_nom(self, obj):
        return obj.createur.nom_complet

    def get_technicien_nom(self, obj):
        return obj.technicien.nom_complet if obj.technicien else None

    def get_categorie_nom(self, obj):
        return obj.categorie.nom if obj.categorie else None


class NotificationSerializer(serializers.ModelSerializer):
    ticket_titre = serializers.SerializerMethodField()

    class Meta:
        model = Notification
        fields = [
            "id",
            "ticket",
            "ticket_titre",
            "type_notif",
            "message",
            "lu",
            "created_at",
        ]

    def get_ticket_titre(self, obj):
        return obj.ticket.titre if obj.ticket else None


class HistoriqueMaterielSerializer(serializers.ModelSerializer):
    utilisateur_nom = serializers.SerializerMethodField()
    effectue_par_nom = serializers.SerializerMethodField()

    class Meta:
        model = HistoriqueMateriel
        fields = [
            "id", "utilisateur_nom", "date_debut", "date_fin",
            "commentaire", "effectue_par_nom",
        ]

    def get_utilisateur_nom(self, obj):
        return obj.utilisateur.nom_complet if obj.utilisateur else "Non affecté"

    def get_effectue_par_nom(self, obj):
        return obj.effectue_par.nom_complet if obj.effectue_par else None


class MaterielSerializer(serializers.ModelSerializer):
    departement = DepartementLightSerializer(read_only=True)
    departement_id = serializers.PrimaryKeyRelatedField(
        queryset=Departement.objects.all(),
        source="departement",
        write_only=True,
        required=False,
        allow_null=True,
    )
    utilisateur = serializers.SerializerMethodField()
    utilisateur_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        source="utilisateur",
        write_only=True,
        required=False,
        allow_null=True,
    )
    type_poste_display = serializers.CharField(source="type_poste", read_only=True)
    os_display = serializers.CharField(source="os", read_only=True)
    etat_display = serializers.CharField(source="get_etat_display", read_only=True)
    origine_display = serializers.SerializerMethodField()
    historique_attribution = HistoriqueMaterielSerializer(many=True, read_only=True)

    class Meta:
        model = Materiel
        fields = [
            "id",
            "departement", "departement_id",
            "code_interne",
            "type_poste", "type_poste_display",
            "marque", "configuration",
            "utilisateur", "utilisateur_id",
            "os", "os_display",
            "logiciels", "fournisseur", "nom_materiel",
            "date_achat", "contrat", "garantie",
            "n_tel", "n_orange", "gsm", "telephone_fixe", "puce_presente",
            "modem_fonctionnel", "pc_fonctionnel", "numero_identifiant", "secteur",
            "etat", "etat_display", "origine", "origine_display", "date_transfert",
            "historique_attribution",
            "created_at", "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at", "date_transfert"]

    def get_utilisateur(self, obj):
        if not obj.utilisateur:
            return None
        return {
            "id": obj.utilisateur.id,
            "username": obj.utilisateur.username,
            "first_name": obj.utilisateur.first_name,
            "last_name": obj.utilisateur.last_name,
            "nom_complet": obj.utilisateur.nom_complet,
        }

    def get_origine_display(self, obj):
        return obj.get_origine_display() if obj.origine else None

class TypePosteSerializer(serializers.ModelSerializer):
    class Meta:
        model = TypePoste
        fields = ["id", "nom", "created_at"]
        read_only_fields = ["created_at"]


class SystemeExploitationSerializer(serializers.ModelSerializer):
    class Meta:
        model = SystemeExploitation
        fields = ["id", "nom", "created_at"]
        read_only_fields = ["created_at"]


class MaterielActifSerializer(serializers.ModelSerializer):
    """Version COMPLÈTE d'un matériel (tous les champs), utilisée à la fois
    pour la checklist de départ (démission/retrait) et pour l'affichage
    détaillé dans la vue "Inventaire par utilisateur" (ligne extensible
    affichant chaque matériel avec toutes ses informations)."""
    etat_display = serializers.CharField(source="get_etat_display", read_only=True)
    origine_display = serializers.SerializerMethodField()

    class Meta:
        model = Materiel
        fields = [
            "id", "code_interne", "type_poste", "marque", "configuration",
            "os", "logiciels", "fournisseur", "nom_materiel",
            "date_achat", "contrat", "garantie",
            "n_tel", "n_orange", "gsm", "telephone_fixe", "puce_presente",
            "modem_fonctionnel", "pc_fonctionnel", "numero_identifiant", "secteur",
            "etat", "etat_display", "origine", "origine_display", "date_transfert",
        ]

    def get_origine_display(self, obj):
        return obj.get_origine_display() if obj.origine else None


class MaterielRetourDepartSerializer(serializers.ModelSerializer):
    champ_accessoire_display = serializers.CharField(source="get_champ_accessoire_display", read_only=True)

    class Meta:
        model = MaterielRetourDepart
        fields = [
            "id", "materiel", "code_interne_snapshot",
            "nom_materiel_snapshot", "type_poste_snapshot", "retourne",
            "champ_accessoire", "champ_accessoire_display", "valeur_accessoire_snapshot",
        ]


class DepartUtilisateurSerializer(serializers.ModelSerializer):
    utilisateur_nom = serializers.CharField(source="utilisateur.nom_complet", read_only=True)
    utilisateur_username = serializers.CharField(source="utilisateur.username", read_only=True)
    motif_display = serializers.CharField(source="get_motif_display", read_only=True)
    effectue_par_nom = serializers.SerializerMethodField()
    materiels = MaterielRetourDepartSerializer(many=True, read_only=True)

    class Meta:
        model = DepartUtilisateur
        fields = [
            "id", "utilisateur", "utilisateur_nom", "utilisateur_username",
            "motif", "motif_display", "date_depart", "commentaire",
            "effectue_par_nom", "materiels",
        ]
        read_only_fields = ["date_depart"]

    def get_effectue_par_nom(self, obj):
        return obj.effectue_par.nom_complet if obj.effectue_par else None
class HistoriqueMaintenanceSerializer(serializers.ModelSerializer):
    signale_par_nom = serializers.SerializerMethodField()
    repare_par_nom = serializers.SerializerMethodField()
    materiel_id = serializers.IntegerField(source="materiel.id", read_only=True)
    en_cours = serializers.SerializerMethodField()

    class Meta:
        model = HistoriqueMaintenance
        fields = [
            "id", "materiel_id",
            "code_interne_snapshot", "type_poste_snapshot", "marque_snapshot",
            "utilisateur_snapshot", "departement_snapshot",
            "date_panne", "date_reparation", "en_cours",
            "signale_par_nom", "repare_par_nom", "commentaire",
        ]

    def get_signale_par_nom(self, obj):
        return obj.signale_par.nom_complet if obj.signale_par else None

    def get_repare_par_nom(self, obj):
        return obj.repare_par.nom_complet if obj.repare_par else None

    def get_en_cours(self, obj):
        return obj.date_reparation is None