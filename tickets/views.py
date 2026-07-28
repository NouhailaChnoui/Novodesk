import io

from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.tokens import default_token_generator
from django.db import transaction
from django.db.models import Count, Q
from django.db.models.functions import TruncMonth, TruncYear
from django.http import HttpResponse
from django.utils import timezone
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .emails import envoyer_email_bienvenue, envoyer_email_notification, envoyer_email_reset_password
from .models import (
    Categorie, Commentaire, Departement, DepartUtilisateur, HistoriqueMateriel,
    HistoriqueMaintenance, HistoriqueTicket, Materiel, MaterielRetourDepart,
    Notification, SystemeExploitation, Ticket, TypePoste, User,
)
from .permissions import IsAdmin, IsAdminOrReadOnly, IsTechnicien
from .serializers import (
    CategorieSerializer, CommentaireSerializer, DepartementSerializer,
    DepartUtilisateurSerializer, HistoriqueMaintenanceSerializer, MaterielActifSerializer,
    MaterielSerializer, NotificationSerializer, ProfilSerializer,
    SystemeExploitationSerializer, TicketListSerializer, TicketSerializer,
    TypePosteSerializer, UserCreateSerializer, UserSerializer, generer_mot_de_passe,
)


def creer_notification(destinataire, ticket, type_notif, message):

    Notification.objects.create(
        destinataire=destinataire, ticket=ticket, type_notif=type_notif, message=message
    )
    sujet_map = {
        "ticket_cree": "Nouveau ticket",
        "ticket_assigne": "Ticket assigné",
        "statut_change": "Statut du ticket modifié",
        "commentaire": "Nouveau commentaire",
        "validation_demandee": "Demande de validation",
        "ticket_valide": "Clôture validée",
        "ticket_refuse": "Clôture refusée",
        "compte_cree": "Compte créé",
    }
    envoyer_email_notification(
        destinataire=destinataire,
        sujet=sujet_map.get(type_notif, "Notification"),
        message=message,
        ticket=ticket,
    )


def creer_historique(ticket, auteur, action_txt, ancien_statut=None, nouveau_statut=None):
    HistoriqueTicket.objects.create(
        ticket=ticket,
        auteur=auteur,
        action=action_txt,
        ancien_statut=ancien_statut,
        nouveau_statut=nouveau_statut,
    )




class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        username = request.data.get("username")
        password = request.data.get("password")
        user = authenticate(username=username, password=password)
        if user is None:
            return Response(
                {"error": "Identifiants incorrects."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        if not user.is_active:
            return Response(
                {"error": "Ce compte a été désactivé. Contactez l'administrateur."},
                status=status.HTTP_403_FORBIDDEN,
            )
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": UserSerializer(user).data,
            }
        )





class ForgotPasswordView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        email = (request.data.get("email") or "").strip()
        message_generique = {
            "message": "Si cet email correspond à un compte, un lien de réinitialisation vient d'être envoyé."
        }
        if not email:
            return Response({"error": "Email requis."}, status=400)
        try:
            user = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            return Response(message_generique)

        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        base_url = settings.FRONTEND_LOGIN_URL.rsplit("/", 1)[0]
        lien_reset = f"{base_url}/reset-password.html?uid={uid}&token={token}"
        envoyer_email_reset_password(user, lien_reset)
        return Response(message_generique)


class ResetPasswordView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        uid = request.data.get("uid")
        token = request.data.get("token")
        new_password = request.data.get("new_password")

        if not new_password or len(new_password) < 8:
            return Response(
                {"error": "Le mot de passe doit contenir au moins 8 caractères."}, status=400
            )
        try:
            user_id = force_str(urlsafe_base64_decode(uid))
            user = User.objects.get(pk=user_id)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            return Response({"error": "Lien de réinitialisation invalide."}, status=400)

        if not default_token_generator.check_token(user, token):
            return Response({"error": "Lien invalide ou expiré. Refaites une demande."}, status=400)

        user.set_password(new_password)
        user.save()
        return Response({"message": "Mot de passe réinitialisé avec succès. Vous pouvez vous connecter."})




class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.select_related("departement").all().order_by("-created_at")

    def get_serializer_class(self):
        if self.action == "create":
            return UserCreateSerializer
        return UserSerializer

    def get_permissions(self):
        if self.action in (
            "create", "update", "partial_update", "destroy", "list",
            "reinitialiser_mot_de_passe", "equipe", "materiels_actifs", "avec_materiels",
        ):
            return [permissions.IsAuthenticated(), IsAdmin()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return User.objects.none()
        if user.role == "admin" or user.is_superuser:
            qs = User.objects.select_related("departement", "responsable").all().order_by("-created_at")
            search = self.request.query_params.get("search")
            est_responsable = self.request.query_params.get("est_responsable")
            groupes = self.request.query_params.get("groupes")
            if search:
                qs = qs.filter(
                    Q(username__icontains=search)
                    | Q(first_name__icontains=search)
                    | Q(last_name__icontains=search)
                    | Q(email__icontains=search)
                    | Q(departement__nom__icontains=search)
                )
            if est_responsable in ("1", "true", "True"):
                qs = qs.filter(est_responsable=True)
            if groupes in ("1", "true", "True"):

                qs = qs.filter(
                    Q(est_responsable=True) | Q(responsable__isnull=True, est_responsable=False)
                )
            return qs
        return User.objects.filter(id=user.id)

    @action(detail=True, methods=["get"], url_path="materiels-actifs")
    def materiels_actifs(self, request, pk=None):
        """Liste du matériel actuellement attribué à cet utilisateur (pour la checklist de départ)."""
        user = self.get_object()
        materiels = Materiel.objects.filter(utilisateur=user)
        return Response(MaterielActifSerializer(materiels, many=True).data)

    @action(detail=True, methods=["get"])
    def equipe(self, request, pk=None):
        """Liste des utilisateurs rattachés à ce responsable (son équipe)."""
        responsable = self.get_object()
        membres = User.objects.filter(responsable=responsable).select_related("departement")
        return Response(UserSerializer(membres, many=True).data)

    def perform_create(self, serializer):
        user = serializer.save()
        mot_de_passe = getattr(user, "mot_de_passe_genere", None)
        lien_connexion = getattr(settings, "FRONTEND_LOGIN_URL", "http://localhost:8000/login.html")
        if mot_de_passe:
            envoyer_email_bienvenue(user, mot_de_passe, lien_connexion)
        Notification.objects.create(
            destinataire=user,
            ticket=None,
            type_notif="compte_cree",
            message=(
                f"Votre compte NovoDesk a été créé par l'administrateur. "
                f"Nom d'utilisateur : {user.username}."
            ),
        )

    @action(detail=False, methods=["get"])
    def me(self, request):
        return Response(UserSerializer(request.user).data)

    @action(detail=False, methods=["get"])
    def techniciens(self, request):
        techniciens = User.objects.filter(role="technicien", is_active=True)
        return Response(UserSerializer(techniciens, many=True).data)

    @action(detail=False, methods=["get"], url_path="avec-materiels")
    def avec_materiels(self, request):
        """
        Liste des utilisateurs avec le nombre de matériels qui leur sont
        actuellement attribués — utilisée pour la vue "Inventaire" groupée
        (une seule ligne par utilisateur, plutôt qu'une ligne par matériel).
        Les mêmes filtres que l'inventaire "à plat" sont supportés : seuls
        les utilisateurs possédant au moins un matériel correspondant aux
        critères choisis sont affichés.
        """
        departement = request.query_params.get("departement")
        type_poste = request.query_params.get("type_poste")
        os_param = request.query_params.get("os")
        etat = request.query_params.get("etat")
        origine = request.query_params.get("origine")
        marque = request.query_params.get("marque")

        materiel_qs = Materiel.objects.filter(utilisateur__isnull=False)
        if departement:
            materiel_qs = materiel_qs.filter(departement_id=departement)
        if type_poste:
            materiel_qs = materiel_qs.filter(type_poste=type_poste)
        if os_param:
            materiel_qs = materiel_qs.filter(os=os_param)
        if etat:
            materiel_qs = materiel_qs.filter(etat=etat)
        if origine:
            materiel_qs = materiel_qs.filter(origine=origine)
        if marque:
            materiel_qs = materiel_qs.filter(marque__icontains=marque)

        qs = (
            User.objects.filter(role__in=["employe", "technicien", "admin"])
            .select_related("departement")
            .annotate(nombre_materiels=Count("materiels_attribues"))
            .filter(nombre_materiels__gt=0)
        )

        filtres_actifs = any([departement, type_poste, os_param, etat, origine, marque])
        if filtres_actifs:
            utilisateur_ids = materiel_qs.values_list("utilisateur_id", flat=True).distinct()
            qs = qs.filter(id__in=utilisateur_ids)

        responsable_id = request.query_params.get("responsable")
        if responsable_id:
            qs = qs.filter(Q(id=responsable_id) | Q(responsable_id=responsable_id))

        search = request.query_params.get("search")
        if search:
            qs = qs.filter(
                Q(username__icontains=search)
                | Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
                | Q(departement__nom__icontains=search)
            )
        qs = qs.order_by("-nombre_materiels", "first_name")
        data = [
            {
                "id": u.id,
                "username": u.username,
                "nom_complet": u.nom_complet,
                "email": u.email,
                "role": u.role,
                "departement": {"id": u.departement.id, "nom": u.departement.nom} if u.departement else None,
                "nombre_materiels": u.nombre_materiels,
            }
            for u in qs
        ]
        return Response(data)

    @action(detail=False, methods=["patch"])
    def update_profile(self, request):

        user = request.user
        if user.role == "admin" or user.is_superuser:
            serializer = UserSerializer(user, data=request.data, partial=True)
        else:
            data = {
                "email": request.data.get("email", user.email),
                "telephone": request.data.get("telephone", user.telephone),
            }
            serializer = ProfilSerializer(user, data=data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=["post"])
    def change_password(self, request):
        user = request.user
        old_password = request.data.get("old_password")
        new_password = request.data.get("new_password")

        if not user.check_password(old_password):
            return Response(
                {"error": "Ancien mot de passe incorrect."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not new_password or len(new_password) < 8:
            return Response(
                {"error": "Le nouveau mot de passe doit contenir au moins 8 caractères."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.set_password(new_password)
        user.doit_changer_mot_de_passe = False
        user.save()
        return Response({"message": "Mot de passe changé avec succès."})

    @action(detail=False, methods=["post"])
    def force_change_password(self, request):

        user = request.user
        new_password = request.data.get("new_password")
        if not new_password or len(new_password) < 8:
            return Response(
                {"error": "Le nouveau mot de passe doit contenir au moins 8 caractères."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.set_password(new_password)
        user.doit_changer_mot_de_passe = False
        user.save()
        return Response({"message": "Mot de passe défini avec succès."})

    @action(detail=True, methods=["post"], url_path="reinitialiser-mot-de-passe")
    def reinitialiser_mot_de_passe(self, request, pk=None):

        target = self.get_object()
        nouveau_mdp = generer_mot_de_passe()
        target.set_password(nouveau_mdp)
        target.doit_changer_mot_de_passe = True
        target.save()
        lien_connexion = getattr(settings, "FRONTEND_LOGIN_URL", "http://localhost:8000/login.html")
        envoyer_email_bienvenue(target, nouveau_mdp, lien_connexion)
        return Response({"message": f"Un nouveau mot de passe a été envoyé à {target.email}."})




class DepartementViewSet(viewsets.ModelViewSet):

    queryset = Departement.objects.all().order_by("nom")
    serializer_class = DepartementSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminOrReadOnly]




class TicketViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.action == "list":
            return TicketListSerializer
        return TicketSerializer

    def get_permissions(self):
        if self.action in ("terminer", "prendre_en_charge", "reassigner"):
            return [permissions.IsAuthenticated(), IsTechnicien()]
        return [permissions.IsAuthenticated()]

    def _base_queryset(self):
        user = self.request.user
        qs = Ticket.objects.select_related("createur", "technicien", "categorie")
        if user.role == "employe":
            qs = qs.filter(createur=user)
        elif user.role == "technicien":

            qs = qs.filter(Q(technicien=user) | Q(technicien__isnull=True))
        return qs

    def _appliquer_filtres(self, qs):
        request = self.request
        statut = request.query_params.get("statut")
        priorite = request.query_params.get("priorite")
        categorie = request.query_params.get("categorie")
        search = request.query_params.get("search")

        if statut:
            qs = qs.filter(statut=statut)
        if priorite:
            qs = qs.filter(priorite=priorite)
        if categorie:
            qs = qs.filter(categorie_id=categorie)
        if search:
            qs = qs.filter(
                Q(titre__icontains=search) | Q(description__icontains=search)
            )
        return qs

    def get_queryset(self):
        qs = self._base_queryset()
        qs = self._appliquer_filtres(qs)

        if self.action == "list":
            qs = qs.exclude(statut="ferme")

        return qs.order_by("-created_at")

    def perform_create(self, serializer):
        ticket = serializer.save(createur=self.request.user)
        creer_historique(ticket, self.request.user, "Ticket créé")
        destinataires = User.objects.filter(role__in=["admin", "technicien"])
        for destinataire in destinataires:
            creer_notification(
                destinataire,
                ticket,
                "ticket_cree",
                f"Nouveau ticket créé : #{ticket.id} - {ticket.titre}",
            )

    def perform_update(self, serializer):
        ancien = self.get_object()
        ancien_statut = ancien.statut
        ticket = serializer.save()

        if ancien_statut != ticket.statut:
            creer_historique(
                ticket,
                self.request.user,
                "Statut changé",
                ancien_statut=ancien_statut,
                nouveau_statut=ticket.statut,
            )
            creer_notification(
                ticket.createur,
                ticket,
                "statut_change",
                f"Statut du ticket #{ticket.id} changé : {ancien_statut} → {ticket.statut}",
            )
            for admin_user in User.objects.filter(role="admin").exclude(id=self.request.user.id):
                creer_notification(
                    admin_user,
                    ticket,
                    "statut_change",
                    f"Statut du ticket #{ticket.id} changé : {ancien_statut} → {ticket.statut}",
                )

            update_fields = ["validation_demandee"]
            ticket.validation_demandee = False
            if ticket.statut == "ferme":
                ticket.ferme_le = timezone.now()
                update_fields.append("ferme_le")
            elif ticket.ferme_le is not None:
                ticket.ferme_le = None
                update_fields.append("ferme_le")
            ticket.save(update_fields=update_fields)

    @action(detail=True, methods=["post"])
    def prendre_en_charge(self, request, pk=None):

        ticket = self.get_object()
        if ticket.technicien_id is not None:
            return Response(
                {"error": f"Ce ticket est déjà pris en charge par {ticket.technicien.nom_complet}."},
                status=400,
            )
        technicien_id = request.data.get("technicien_id")
        if technicien_id:
            try:
                cible = User.objects.get(id=technicien_id, role="technicien")
            except User.DoesNotExist:
                return Response({"error": "Technicien introuvable."}, status=404)
        else:
            cible = request.user

        ticket.technicien = cible
        ticket.statut = "en_cours"
        ticket.save()

        if cible.id == request.user.id:
            creer_historique(ticket, request.user, f"Pris en charge par {request.user.nom_complet}")
        else:
            creer_historique(
                ticket, request.user,
                f"Pris en charge par {request.user.nom_complet} et assigné à {cible.nom_complet}",
            )
            creer_notification(
                cible, ticket, "ticket_assigne",
                f"Le ticket #{ticket.id} vous a été assigné par {request.user.nom_complet}.",
            )
        creer_notification(
            ticket.createur,
            ticket,
            "ticket_assigne",
            f"Votre ticket #{ticket.id} a été pris en charge par {cible.nom_complet}.",
        )
        return Response(TicketSerializer(ticket).data)

    @action(detail=True, methods=["post"])
    def reassigner(self, request, pk=None):

        ticket = self.get_object()
        if ticket.technicien_id != request.user.id:
            return Response(
                {"error": "Seul le technicien actuellement en charge peut réassigner ce ticket."},
                status=403,
            )
        nouveau_id = request.data.get("technicien_id")
        try:
            nouveau_technicien = User.objects.get(id=nouveau_id, role="technicien")
        except User.DoesNotExist:
            return Response({"error": "Technicien introuvable."}, status=404)
        if nouveau_technicien.id == request.user.id:
            return Response({"error": "Ce ticket vous est déjà assigné."}, status=400)

        ancien_technicien = ticket.technicien
        ticket.technicien = nouveau_technicien
        ticket.save()
        creer_historique(
            ticket, request.user,
            f"Réassigné de {ancien_technicien.nom_complet} à {nouveau_technicien.nom_complet}",
        )
        creer_notification(
            nouveau_technicien,
            ticket,
            "ticket_assigne",
            f"Le ticket #{ticket.id} vous a été réassigné par {request.user.nom_complet}.",
        )
        creer_notification(
            ticket.createur,
            ticket,
            "statut_change",
            f"Votre ticket #{ticket.id} a été réassigné à {nouveau_technicien.nom_complet}.",
        )
        return Response(TicketSerializer(ticket).data)

    @action(detail=True, methods=["post"])
    def terminer(self, request, pk=None):

        ticket = self.get_object()
        if ticket.technicien_id != request.user.id:
            return Response(
                {"error": "Vous n'êtes pas le technicien assigné à ce ticket."},
                status=403,
            )
        if ticket.statut == "ferme":
            return Response({"error": "Ce ticket est déjà fermé."}, status=400)

        ticket.demander_validation()
        creer_historique(
            ticket, request.user, "Intervention terminée — validation demandée à l'utilisateur"
        )
        creer_notification(
            ticket.createur,
            ticket,
            "validation_demandee",
            (
                f"Le technicien a terminé son intervention sur le ticket #{ticket.id}. "
                "Merci de valider ou refuser la clôture."
            ),
        )
        return Response(TicketSerializer(ticket).data)

    @action(detail=True, methods=["post"])
    def valider(self, request, pk=None):
        ticket = self.get_object()
        if request.user.role != "admin" and ticket.createur_id != request.user.id:
            return Response(
                {"error": "Seul le créateur du ticket peut valider sa clôture."},
                status=403,
            )
        if not ticket.validation_demandee:
            return Response({"error": "Aucune demande de validation en cours."}, status=400)

        ancien_statut = ticket.statut
        ticket.valider_cloture()
        creer_historique(
            ticket, request.user, "Clôture validée par l'utilisateur",
            ancien_statut=ancien_statut, nouveau_statut="ferme",
        )
        if ticket.technicien:
            creer_notification(
                ticket.technicien,
                ticket,
                "ticket_valide",
                f"L'utilisateur a validé la clôture du ticket #{ticket.id}. Le ticket est fermé.",
            )
        return Response(TicketSerializer(ticket).data)

    @action(detail=True, methods=["post"])
    def refuser(self, request, pk=None):
        ticket = self.get_object()
        if request.user.role != "admin" and ticket.createur_id != request.user.id:
            return Response(
                {"error": "Seul le créateur du ticket peut refuser la clôture."},
                status=403,
            )
        if not ticket.validation_demandee:
            return Response({"error": "Aucune demande de validation en cours."}, status=400)

        motif = (request.data.get("motif") or "").strip()
        ticket.refuser_cloture()
        action_txt = "Clôture refusée par l'utilisateur"
        if motif:
            action_txt += f" — motif : {motif}"
        creer_historique(ticket, request.user, action_txt)
        if ticket.technicien:
            message = f"L'utilisateur a refusé la clôture du ticket #{ticket.id}."
            if motif:
                message += f" Motif : {motif}"
            creer_notification(ticket.technicien, ticket, "ticket_refuse", message)
        return Response(TicketSerializer(ticket).data)


    @action(detail=True, methods=["post"])
    def commenter(self, request, pk=None):
        ticket = self.get_object()
        contenu = request.data.get("contenu")
        if not contenu:
            return Response({"error": "Le contenu est requis."}, status=400)
        commentaire = Commentaire.objects.create(
            ticket=ticket, auteur=request.user, contenu=contenu
        )
        if ticket.createur != request.user:
            creer_notification(
                ticket.createur,
                ticket,
                "commentaire",
                f"Nouveau commentaire sur votre ticket #{ticket.id}",
            )
        if ticket.technicien and ticket.technicien != request.user:
            creer_notification(
                ticket.technicien,
                ticket,
                "commentaire",
                f"Nouveau commentaire sur le ticket #{ticket.id}",
            )
        return Response(CommentaireSerializer(commentaire).data, status=201)



    def _queryset_historique(self):
        qs = self._base_queryset().filter(statut="ferme")
        qs = self._appliquer_filtres(qs)
        return qs.order_by("-ferme_le")

    @action(detail=False, methods=["get"])
    def historique(self, request):
        qs = self._queryset_historique()
        page = self.paginate_queryset(qs)
        serializer = TicketListSerializer(page if page is not None else qs, many=True)
        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)

    @action(detail=False, methods=["get"], url_path="historique/export")
    def export_excel(self, request):
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font
        except ImportError:
            return Response(
                {"error": "La librairie openpyxl n'est pas installée sur le serveur."},
                status=500,
            )

        qs = self._queryset_historique()

        wb = Workbook()
        ws = wb.active
        ws.title = "Historique tickets"
        entetes = [
            "ID", "Titre", "Priorité", "Créateur", "Technicien",
            "Catégorie", "Créé le", "Fermé le",
        ]
        ws.append(entetes)
        for cell in ws[1]:
            cell.font = Font(bold=True)

        for ticket in qs:
            ws.append([
                ticket.id,
                ticket.titre,
                ticket.get_priorite_display(),
                ticket.createur.nom_complet,
                ticket.technicien.nom_complet if ticket.technicien else "",
                ticket.categorie.nom if ticket.categorie else "",
                ticket.created_at.strftime("%d/%m/%Y %H:%M") if ticket.created_at else "",
                ticket.ferme_le.strftime("%d/%m/%Y %H:%M") if ticket.ferme_le else "",
            ])

        for col in ws.columns:
            largeur = max((len(str(c.value)) for c in col if c.value is not None), default=10)
            ws.column_dimensions[col[0].column_letter].width = min(largeur + 2, 40)

        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        response = HttpResponse(
            buffer.read(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = 'attachment; filename="historique_tickets.xlsx"'
        return response




class CategorieViewSet(viewsets.ModelViewSet):
    queryset = Categorie.objects.annotate(nb_tickets=Count("tickets"))
    serializer_class = CategorieSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminOrReadOnly]




class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(destinataire=self.request.user)

    @action(detail=False, methods=["post"])
    def marquer_lues(self, request):
        Notification.objects.filter(destinataire=request.user, lu=False).update(lu=True)
        return Response({"message": "Toutes les notifications marquées comme lues."})

    @action(detail=True, methods=["post"])
    def marquer_lue(self, request, pk=None):
        notif = self.get_object()
        notif.lu = True
        notif.save()
        return Response({"message": "Notification marquée comme lue."})




class StatistiquesView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        from collections import Counter

        tickets = Ticket.objects.all()

        depuis_12_mois = timezone.now() - timezone.timedelta(days=365)
        dates_recentes = tickets.filter(created_at__gte=depuis_12_mois).values_list("created_at", flat=True)
        mois_counter = Counter()
        for dt in dates_recentes:
            local_dt = timezone.localtime(dt) if timezone.is_aware(dt) else dt
            mois_counter[local_dt.strftime("%Y-%m")] += 1
        tickets_par_mois = [{"mois": k, "nb": v} for k, v in sorted(mois_counter.items())]

        annee_counter = Counter()
        for dt in tickets.values_list("created_at", flat=True):
            local_dt = timezone.localtime(dt) if timezone.is_aware(dt) else dt
            annee_counter[str(local_dt.year)] += 1
        tickets_par_annee = [{"annee": k, "nb": v} for k, v in sorted(annee_counter.items())]

        stats = {
            "total_tickets": tickets.count(),
            "tickets_en_cours": tickets.filter(statut="en_cours").count(),
            "tickets_en_attente_validation": tickets.filter(validation_demandee=True).count(),
            "tickets_fermes": tickets.filter(statut="ferme").count(),
            "tickets_critiques": tickets.filter(priorite="critique").count(),
            "tickets_majeurs": tickets.filter(priorite="majeur").count(),
            "tickets_mineurs": tickets.filter(priorite="mineur").count(),
            "total_utilisateurs": User.objects.filter(role="employe").count(),
            "total_techniciens": User.objects.filter(role="technicien").count(),
            "total_departements": Departement.objects.count(),
            "tickets_par_categorie": list(
                Categorie.objects.annotate(nb=Count("tickets")).values("nom", "nb")
            ),
            "tickets_par_mois": tickets_par_mois,
            "tickets_par_annee": tickets_par_annee,
        }
        return Response(stats)




class MaterielViewSet(viewsets.ModelViewSet):

    serializer_class = MaterielSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdmin]
    pagination_class = None

    ORDERING_FIELDS = {
        "code_interne", "type_poste", "marque", "nom_materiel",
        "date_achat", "etat", "created_at", "date_transfert",
    }

    def get_queryset(self):
        qs = Materiel.objects.select_related("departement", "utilisateur")
        request = self.request
        search = request.query_params.get("search")
        departement = request.query_params.get("departement")
        type_poste = request.query_params.get("type_poste")
        etat = request.query_params.get("etat")
        origine = request.query_params.get("origine")
        responsable = request.query_params.get("responsable")
        ordering = request.query_params.get("ordering")

        if search:
            qs = qs.filter(
                Q(code_interne__icontains=search)
                | Q(nom_materiel__icontains=search)
                | Q(marque__icontains=search)
                | Q(type_poste__icontains=search)
                | Q(fournisseur__icontains=search)
                | Q(departement__nom__icontains=search)
                | Q(secteur__icontains=search)
                | Q(gsm__icontains=search)
                | Q(n_tel__icontains=search)
                | Q(n_orange__icontains=search)
                | Q(telephone_fixe__icontains=search)
                | Q(utilisateur__first_name__icontains=search)
                | Q(utilisateur__last_name__icontains=search)
                | Q(utilisateur__username__icontains=search)
            )
        if departement:
            qs = qs.filter(departement_id=departement)
        if type_poste:
            qs = qs.filter(type_poste=type_poste)
        if etat:
            qs = qs.filter(etat=etat)
        if origine:
            qs = qs.filter(origine=origine)
        if responsable:

            qs = qs.filter(
                Q(utilisateur_id=responsable) | Q(utilisateur__responsable_id=responsable)
            )

        if ordering:
            field = ordering.lstrip("-")
            if field in self.ORDERING_FIELDS:
                qs = qs.order_by(ordering)
            else:
                qs = qs.order_by("-created_at")
        else:
            qs = qs.order_by("-created_at")
        return qs

    MAINTENANCE_ETATS = {"hors_service", "en_reparation"}

    @staticmethod
    def _transferer_historique(materiel, nouvel_utilisateur, effectue_par, commentaire=""):
        """
        Clôture l'affectation en cours (le cas échéant), ouvre une nouvelle
        entrée d'historique d'attribution si un nouvel utilisateur est
        fourni, et met à jour la date de dernier transfert du matériel.
        """
        HistoriqueMateriel.objects.filter(materiel=materiel, date_fin__isnull=True).update(
            date_fin=timezone.now()
        )
        materiel.date_transfert = timezone.now()
        materiel.save(update_fields=["date_transfert"])
        if nouvel_utilisateur is not None:
            HistoriqueMateriel.objects.create(
                materiel=materiel,
                utilisateur=nouvel_utilisateur,
                effectue_par=effectue_par,
                commentaire=commentaire or "Transfert",
            )

    def perform_create(self, serializer):
        materiel = serializer.save()
        if materiel.utilisateur:
            materiel.date_transfert = timezone.now()
            materiel.save(update_fields=["date_transfert"])
            HistoriqueMateriel.objects.create(
                materiel=materiel,
                utilisateur=materiel.utilisateur,
                effectue_par=self.request.user,
                commentaire="Affectation initiale",
            )
        if materiel.etat in self.MAINTENANCE_ETATS:
            self._gerer_maintenance(materiel, materiel.etat, self.request.user)

    def perform_update(self, serializer):
        ancien = self.get_object()
        ancien_utilisateur_id = ancien.utilisateur_id
        ancien_etat = ancien.etat
        materiel = serializer.save()

        # Un matériel envoyé en maintenance (Hors service / En réparation)
        # est automatiquement retiré de son utilisateur : il ne peut plus
        # être considéré comme en sa possession tant qu'il n'est pas réparé.
        if materiel.etat in self.MAINTENANCE_ETATS and materiel.utilisateur_id is not None:
            materiel.utilisateur = None
            materiel.save(update_fields=["utilisateur"])

        if materiel.utilisateur_id != ancien_utilisateur_id:
            self._transferer_historique(materiel, materiel.utilisateur, self.request.user)

        if ancien_etat != materiel.etat:
            self._gerer_maintenance(materiel, materiel.etat, self.request.user, ancien_etat)

    @staticmethod
    def _gerer_maintenance(materiel, nouvel_etat, utilisateur, ancien_etat=None):
        """
        Ouvre automatiquement une entrée d'historique de maintenance lorsqu'un
        matériel passe à l'état "Hors service" ou "En réparation", et la
        clôture (date de réparation) lorsqu'il en ressort (action "Réparé").
        """
        etait_en_maintenance = ancien_etat in MaterielViewSet.MAINTENANCE_ETATS
        est_en_maintenance = nouvel_etat in MaterielViewSet.MAINTENANCE_ETATS

        if est_en_maintenance and not etait_en_maintenance:
            HistoriqueMaintenance.objects.create(
                materiel=materiel,
                code_interne_snapshot=materiel.code_interne,
                type_poste_snapshot=materiel.type_poste,
                marque_snapshot=materiel.marque,
                utilisateur_snapshot=materiel.utilisateur.nom_complet if materiel.utilisateur else None,
                departement_snapshot=materiel.departement.nom if materiel.departement else None,
                signale_par=utilisateur,
            )
        elif etait_en_maintenance and not est_en_maintenance:
            HistoriqueMaintenance.objects.filter(materiel=materiel, date_reparation__isnull=True).update(
                date_reparation=timezone.now(), repare_par=utilisateur,
            )

    @action(detail=True, methods=["post"])
    def transferer(self, request, pk=None):
        materiel = self.get_object()
        ancien_etat = materiel.etat
        utilisateur_id = request.data.get("utilisateur_id")
        commentaire = (request.data.get("commentaire") or "").strip()

        nouvel_utilisateur = None
        if utilisateur_id:
            try:
                nouvel_utilisateur = User.objects.get(pk=utilisateur_id)
            except User.DoesNotExist:
                return Response({"error": "Utilisateur introuvable."}, status=404)

        materiel.utilisateur = nouvel_utilisateur
        materiel.etat = "attribue" if nouvel_utilisateur else "disponible"
        materiel.save(update_fields=["utilisateur", "etat"])
        self._transferer_historique(materiel, nouvel_utilisateur, request.user, commentaire)
        if ancien_etat != materiel.etat:
            self._gerer_maintenance(materiel, materiel.etat, request.user, ancien_etat)
        return Response(MaterielSerializer(materiel).data)

    @action(detail=False, methods=["post"], url_path="ajouter-plusieurs")
    def ajouter_plusieurs(self, request):
        """
        Ajoute plusieurs matériels en une seule requête, tous attribués au
        même utilisateur (ex : PC + écran + clavier + souris + téléphone
        pour un même employé). Chaque matériel doit avoir au minimum un
        code_interne (unique) et un type_poste ; les autres champs sont
        optionnels et communs ou spécifiques à chaque ligne.
        """
        utilisateur_id = request.data.get("utilisateur_id")
        departement_id = request.data.get("departement_id")
        materiels_payload = request.data.get("materiels", [])

        if not materiels_payload:
            return Response({"error": "Aucun matériel fourni."}, status=400)

        utilisateur = None
        if utilisateur_id:
            try:
                utilisateur = User.objects.get(pk=utilisateur_id)
            except User.DoesNotExist:
                return Response({"error": "Utilisateur introuvable."}, status=404)

        departement = None
        if departement_id:
            try:
                departement = Departement.objects.get(pk=departement_id)
            except Departement.DoesNotExist:
                return Response({"error": "Département introuvable."}, status=404)

        codes = [m.get("code_interne", "").strip() for m in materiels_payload]
        if any(not c for c in codes):
            return Response({"error": "Chaque matériel doit avoir un Code Interne."}, status=400)
        if len(codes) != len(set(codes)):
            return Response({"error": "Des codes internes sont dupliqués dans la liste."}, status=400)
        existants = Materiel.objects.filter(code_interne__in=codes).values_list("code_interne", flat=True)
        if existants:
            return Response(
                {"error": f"Ces codes internes existent déjà : {', '.join(existants)}"},
                status=400,
            )

        crees = []
        with transaction.atomic():
            for item in materiels_payload:
                etat_item = item.get("etat") or ("attribue" if utilisateur else "disponible")
                materiel = Materiel.objects.create(
                    code_interne=item.get("code_interne", "").strip(),
                    type_poste=item.get("type_poste", "").strip(),
                    marque=item.get("marque") or None,
                    configuration=item.get("configuration") or None,
                    os=item.get("os") or None,
                    logiciels=item.get("logiciels") or None,
                    fournisseur=item.get("fournisseur") or None,
                    nom_materiel=item.get("nom_materiel") or None,
                    date_achat=item.get("date_achat") or None,
                    contrat=item.get("contrat") or None,
                    garantie=item.get("garantie") or None,
                    n_tel=item.get("n_tel") or None,
                    n_orange=item.get("n_orange") or None,
                    gsm=item.get("gsm") or None,
                    telephone_fixe=item.get("telephone_fixe") or None,
                    numero_identifiant=item.get("numero_identifiant") or None,
                    secteur=item.get("secteur") or None,
                    origine=item.get("origine") or None,
                    utilisateur=utilisateur,
                    departement=departement,
                    etat=etat_item,
                )
                if utilisateur:
                    materiel.date_transfert = timezone.now()
                    materiel.save(update_fields=["date_transfert"])
                    HistoriqueMateriel.objects.create(
                        materiel=materiel,
                        utilisateur=utilisateur,
                        effectue_par=request.user,
                        commentaire="Affectation initiale (ajout groupé)",
                    )
                crees.append(materiel)
        return Response(MaterielSerializer(crees, many=True).data, status=201)

    @action(detail=False, methods=["get"], url_path="historique-pannes")
    def historique_pannes(self, request):
        """Historique de maintenance (liste). ?en_cours=1 = uniquement le matériel actuellement en maintenance."""
        qs = HistoriqueMaintenance.objects.select_related("materiel", "signale_par", "repare_par")
        if request.query_params.get("en_cours") in ("1", "true", "True"):
            qs = qs.filter(date_reparation__isnull=True)
        return Response(HistoriqueMaintenanceSerializer(qs, many=True).data)

    @action(detail=False, methods=["get"], url_path="stock-disponible")
    def stock_disponible(self, request):
        """
        Matériels disponibles pour une nouvelle attribution : état Disponible,
        non attribués, ni Hors service, ni En réparation.
        """
        qs = self.get_queryset().filter(etat="disponible", utilisateur__isnull=True)
        return Response(MaterielSerializer(qs, many=True).data)

    @action(detail=True, methods=["post"], url_path="marquer-repare")
    def marquer_repare(self, request, pk=None):
        """
        Marque ce matériel comme réparé. Un utilisateur peut optionnellement
        être choisi pour lui réattribuer immédiatement le matériel ; sinon il
        redevient simplement Disponible (visible dans le Stock disponible).
        """
        materiel = self.get_object()
        if materiel.etat not in self.MAINTENANCE_ETATS:
            return Response({"error": "Ce matériel n'est pas actuellement en maintenance."}, status=400)

        ancien_etat = materiel.etat
        utilisateur_id = request.data.get("utilisateur_id")
        nouvel_utilisateur = None
        if utilisateur_id:
            try:
                nouvel_utilisateur = User.objects.get(pk=utilisateur_id)
            except User.DoesNotExist:
                return Response({"error": "Utilisateur introuvable."}, status=404)

        materiel.utilisateur = nouvel_utilisateur
        materiel.etat = "attribue" if nouvel_utilisateur else "disponible"
        materiel.save(update_fields=["utilisateur", "etat"])
        self._gerer_maintenance(materiel, materiel.etat, request.user, ancien_etat)
        if nouvel_utilisateur:
            self._transferer_historique(materiel, nouvel_utilisateur, request.user, "Remis en service après réparation")
        return Response(MaterielSerializer(materiel).data)

    @action(detail=False, methods=["get"])
    def choices(self, request):
        return Response({
            "type_poste": [{"value": t.nom, "label": t.nom} for t in TypePoste.objects.all()],
            "os": [{"value": o.nom, "label": o.nom} for o in SystemeExploitation.objects.all()],
            "etat": [{"value": v, "label": l} for v, l in Materiel.ETAT_CHOICES],
            "origine": [{"value": v, "label": l} for v, l in Materiel.ORIGINE_CHOICES],
        })

    @action(detail=False, methods=["get"], url_path="export")
    def export_excel(self, request):
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font
        except ImportError:
            return Response(
                {"error": "La librairie openpyxl n'est pas installée sur le serveur."},
                status=500,
            )

        qs = self.get_queryset()

        wb = Workbook()
        ws = wb.active
        ws.title = "Inventaire IT"
        entetes = [
            "Service/Département", "Code Interne", "Type de Poste", "Marque",
            "Configuration", "Utilisateur", "OS", "Logiciels", "Fournisseur",
            "Nom Matériel", "Date d'achat", "Contrat", "Garantie",
            "N° Tél", "N° Orange", "GSM", "Téléphone Fixe", "Puce présente",
            "Secteur", "Modem fonctionnel", "PC fonctionnel", "N° / Identifiant",
            "Date de transfert", "État", "Origine (Neuf/Occasion/Première main)",
        ]
        ws.append(entetes)
        for cell in ws[1]:
            cell.font = Font(bold=True)

        for m in qs:
            ws.append([
                m.departement.nom if m.departement else "",
                m.code_interne,
                m.type_poste,
                m.marque or "",
                m.configuration or "",
                m.utilisateur.nom_complet if m.utilisateur else "",
                m.os or "",
                m.logiciels or "",
                m.fournisseur or "",
                m.nom_materiel or "",
                m.date_achat.strftime("%d/%m/%Y") if m.date_achat else "",
                m.contrat or "",
                m.garantie or "",
                m.n_tel or "",
                m.n_orange or "",
                m.gsm or "",
                m.telephone_fixe or "",
                "Oui" if m.puce_presente else "Non",
                m.secteur or "",
                "Oui" if m.modem_fonctionnel else "Non",
                "Oui" if m.pc_fonctionnel else "Non",
                m.numero_identifiant or "",
                m.date_transfert.strftime("%d/%m/%Y %H:%M") if m.date_transfert else "",
                m.get_etat_display(),
                m.get_origine_display() if m.origine else "",
            ])

        for col in ws.columns:
            largeur = max((len(str(c.value)) for c in col if c.value is not None), default=10)
            ws.column_dimensions[col[0].column_letter].width = min(largeur + 2, 40)

        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        response = HttpResponse(
            buffer.read(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = 'attachment; filename="inventaire_it.xlsx"'
        return response




class TypePosteViewSet(viewsets.ModelViewSet):
    queryset = TypePoste.objects.all()
    serializer_class = TypePosteSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminOrReadOnly]


class SystemeExploitationViewSet(viewsets.ModelViewSet):
    queryset = SystemeExploitation.objects.all()
    serializer_class = SystemeExploitationSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminOrReadOnly]




class DepartUtilisateurViewSet(viewsets.ModelViewSet):

    queryset = DepartUtilisateur.objects.select_related("utilisateur", "effectue_par").prefetch_related("materiels")
    serializer_class = DepartUtilisateurSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdmin]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        qs = super().get_queryset()
        search = self.request.query_params.get("search")
        if search:
            qs = qs.filter(
                Q(utilisateur__username__icontains=search)
                | Q(utilisateur__first_name__icontains=search)
                | Q(utilisateur__last_name__icontains=search)
            )
        return qs.order_by("-date_depart")

    def create(self, request, *args, **kwargs):

        utilisateur_id = request.data.get("utilisateur_id")
        motif = request.data.get("motif")
        commentaire = (request.data.get("commentaire") or "").strip()
        materiels_payload = request.data.get("materiels", [])

        if not utilisateur_id or motif not in dict(DepartUtilisateur.MOTIF_CHOICES):
            return Response({"error": "utilisateur_id et motif (demission/retrait) sont requis."}, status=400)
        try:
            utilisateur = User.objects.get(pk=utilisateur_id)
        except User.DoesNotExist:
            return Response({"error": "Utilisateur introuvable."}, status=404)

        depart = DepartUtilisateur.objects.create(
            utilisateur=utilisateur,
            motif=motif,
            commentaire=commentaire,
            effectue_par=request.user,
        )

        for item in materiels_payload:
            materiel_id = item.get("materiel_id")
            retourne = bool(item.get("retourne"))
            champ_accessoire = item.get("champ_accessoire") or None
            try:
                materiel = Materiel.objects.get(pk=materiel_id)
            except Materiel.DoesNotExist:
                continue

            if champ_accessoire:
                # Ligne dédiée à un accessoire (N° Tél, N° Orange, GSM,
                # Téléphone Fixe) : traçabilité indépendante, sans toucher au
                # matériel principal (déjà géré par sa propre ligne ci-dessous).
                valeur = getattr(materiel, champ_accessoire, None)
                MaterielRetourDepart.objects.create(
                    depart=depart,
                    materiel=materiel,
                    code_interne_snapshot=materiel.code_interne,
                    nom_materiel_snapshot=materiel.nom_materiel,
                    type_poste_snapshot=materiel.type_poste,
                    retourne=retourne,
                    champ_accessoire=champ_accessoire,
                    valeur_accessoire_snapshot=valeur,
                )
                continue

            MaterielRetourDepart.objects.create(
                depart=depart,
                materiel=materiel,
                code_interne_snapshot=materiel.code_interne,
                nom_materiel_snapshot=materiel.nom_materiel,
                type_poste_snapshot=materiel.type_poste,
                retourne=retourne,
            )


            materiel.utilisateur = None
            materiel.etat = "disponible" if retourne else "hors_service"
            materiel.save(update_fields=["utilisateur", "etat"])
            MaterielViewSet._transferer_historique(
                materiel, None, request.user,
                f"{'Restitué' if retourne else 'Non restitué'} suite à {dict(DepartUtilisateur.MOTIF_CHOICES)[motif].lower()} de {utilisateur.nom_complet}",
            )

        return Response(DepartUtilisateurSerializer(depart).data, status=201)

    @action(detail=False, methods=["get"], url_path="export")
    def export_excel(self, request):
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font
        except ImportError:
            return Response(
                {"error": "La librairie openpyxl n'est pas installée sur le serveur."},
                status=500,
            )

        qs = self.get_queryset()
        wb = Workbook()
        ws = wb.active
        ws.title = "Départs utilisateurs"
        entetes = ["Utilisateur", "Motif", "Date de départ", "Code Interne", "Type de Poste", "Matériel Restitué", "Commentaire"]
        ws.append(entetes)
        for cell in ws[1]:
            cell.font = Font(bold=True)

        for depart in qs:
            lignes = list(depart.materiels.all())
            if not lignes:
                ws.append([
                    depart.utilisateur.nom_complet, depart.get_motif_display(),
                    depart.date_depart.strftime("%d/%m/%Y"), "", "", "", depart.commentaire or "",
                ])
            for ligne in lignes:
                type_affiche = ligne.get_champ_accessoire_display() if ligne.champ_accessoire else ligne.type_poste_snapshot
                ws.append([
                    depart.utilisateur.nom_complet,
                    depart.get_motif_display(),
                    depart.date_depart.strftime("%d/%m/%Y"),
                    ligne.code_interne_snapshot or "",
                    type_affiche or "",
                    "Oui" if ligne.retourne else "Non",
                    depart.commentaire or "",
                ])

        for col in ws.columns:
            largeur = max((len(str(c.value)) for c in col if c.value is not None), default=10)
            ws.column_dimensions[col[0].column_letter].width = min(largeur + 2, 40)

        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        response = HttpResponse(
            buffer.read(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = 'attachment; filename="historique_departs.xlsx"'
        return response
