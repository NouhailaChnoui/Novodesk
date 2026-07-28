from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone


class Departement(models.Model):
    nom = models.CharField(max_length=100, unique=True)
    telephone_local = models.CharField(
        max_length=20, blank=True, null=True,
        verbose_name="Téléphone local",
        help_text="Numéro / poste téléphonique local du département",
    )
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "departements"
        ordering = ["nom"]
        verbose_name = "Département"
        verbose_name_plural = "Départements"

    def __str__(self):
        return self.nom


class User(AbstractUser):
    ROLE_CHOICES = [
        ("admin", "Administrateur"),
        ("technicien", "Technicien IT"),
        ("employe", "Employé"),
    ]
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="employe")
    telephone = models.CharField(max_length=20, blank=True, null=True)
    departement = models.ForeignKey(
        Departement,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="membres",
    )
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
    est_responsable = models.BooleanField(default=False, verbose_name="Responsable d'équipe")
    doit_changer_mot_de_passe = models.BooleanField(
        default=False,
        verbose_name="Doit changer son mot de passe",
        help_text="Vrai si le mot de passe actuel a été généré automatiquement "
                  "(création de compte ou réinitialisation par l'Admin) et doit "
                  "être changé par l'utilisateur avant d'accéder à l'application.",
    )
    responsable = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="equipe",
        verbose_name="Responsable",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "users"

    def save(self, *args, **kwargs):

        if self.is_superuser:
            self.role = "admin"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.username} ({self.role})"

    @property
    def nom_complet(self):
        return f"{self.first_name} {self.last_name}".strip() or self.username


class Categorie(models.Model):
    nom = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "categories"

    def __str__(self):
        return self.nom


class Ticket(models.Model):
    PRIORITE_CHOICES = [
        ("critique", "Critique"),
        ("majeur", "Majeur"),
        ("mineur", "Mineur"),
    ]

    STATUT_CHOICES = [
        ("en_cours", "En Cours"),
        ("ferme", "Fermé"),
    ]

    titre = models.CharField(max_length=200)
    description = models.TextField()
    priorite = models.CharField(
        max_length=20, choices=PRIORITE_CHOICES, default="mineur"
    )
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default="en_cours")
    categorie = models.ForeignKey(
        Categorie, on_delete=models.SET_NULL, null=True, related_name="tickets"
    )
    createur = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="tickets_crees"
    )
    technicien = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tickets_assignes",
    )
    fichier_joint = models.FileField(
        upload_to="tickets/fichiers/", blank=True, null=True
    )

    validation_demandee = models.BooleanField(default=False)
    validation_demandee_le = models.DateTimeField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    ferme_le = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = "tickets"
        ordering = ["-created_at"]

    def __str__(self):
        return f"#{self.id} - {self.titre} [{self.statut}]"

    def demander_validation(self):
        self.validation_demandee = True
        self.validation_demandee_le = timezone.now()
        self.save(update_fields=["validation_demandee", "validation_demandee_le"])

    def valider_cloture(self):
        self.statut = "ferme"
        self.validation_demandee = False
        self.ferme_le = timezone.now()
        self.save(update_fields=["statut", "validation_demandee", "ferme_le"])

    def refuser_cloture(self):
        self.validation_demandee = False
        self.statut = "en_cours"
        self.save(update_fields=["statut", "validation_demandee"])

    def fermer(self):
        self.statut = "ferme"
        self.validation_demandee = False
        self.ferme_le = timezone.now()
        self.save(update_fields=["statut", "validation_demandee", "ferme_le"])


class Commentaire(models.Model):
    ticket = models.ForeignKey(
        Ticket, on_delete=models.CASCADE, related_name="commentaires"
    )
    auteur = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="commentaires"
    )
    contenu = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "commentaires"
        ordering = ["created_at"]

    def __str__(self):
        return f"Commentaire de {self.auteur.username} sur ticket #{self.ticket.id}"


class Notification(models.Model):
    TYPE_CHOICES = [
        ("ticket_cree", "Ticket Créé"),
        ("ticket_assigne", "Ticket Assigné"),
        ("statut_change", "Statut Changé"),
        ("commentaire", "Nouveau Commentaire"),
        ("validation_demandee", "Demande de Validation"),
        ("ticket_valide", "Ticket Validé"),
        ("ticket_refuse", "Clôture Refusée"),
        ("compte_cree", "Compte Créé"),
    ]
    destinataire = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="notifications"
    )
    ticket = models.ForeignKey(
        Ticket, on_delete=models.CASCADE, related_name="notifications",
        null=True, blank=True,
    )
    type_notif = models.CharField(max_length=30, choices=TYPE_CHOICES)
    message = models.TextField()
    lu = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notifications"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Notification [{self.type_notif}] pour {self.destinataire.username}"


class HistoriqueTicket(models.Model):
    ticket = models.ForeignKey(
        Ticket, on_delete=models.CASCADE, related_name="historique"
    )
    auteur = models.ForeignKey(User, on_delete=models.CASCADE)
    action = models.CharField(max_length=200)
    ancien_statut = models.CharField(max_length=20, blank=True, null=True)
    nouveau_statut = models.CharField(max_length=20, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "historique_tickets"
        ordering = ["created_at"]

    def __str__(self):
        return f"Historique ticket #{self.ticket.id}: {self.action}"


class TypePoste(models.Model):
    nom = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "types_poste"
        ordering = ["nom"]
        verbose_name = "Type de poste"
        verbose_name_plural = "Types de poste"

    def __str__(self):
        return self.nom


class SystemeExploitation(models.Model):
    nom = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "systemes_exploitation"
        ordering = ["nom"]
        verbose_name = "Système d'exploitation"
        verbose_name_plural = "Systèmes d'exploitation"

    def __str__(self):
        return self.nom


class Materiel(models.Model):

    ETAT_CHOICES = [
        ("disponible", "Disponible"),
        ("attribue", "Attribué"),
        ("en_reparation", "En réparation"),
        ("hors_service", "Hors service"),
    ]
    ORIGINE_CHOICES = [
        ("neuf", "Neuf"),
        ("occasion", "Occasion"),
        ("premiere_main", "Première main"),
    ]

    departement = models.ForeignKey(
        Departement, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="materiels", verbose_name="Service / Département",
    )
    code_interne = models.CharField(max_length=50, unique=True, verbose_name="Code Interne")

    type_poste = models.CharField(max_length=100, verbose_name="Type de Poste")
    marque = models.CharField(max_length=100, blank=True, null=True, verbose_name="Marque")
    configuration = models.CharField(max_length=255, blank=True, null=True, verbose_name="Configuration")
    utilisateur = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="materiels_attribues", verbose_name="Utilisateur",
    )
    os = models.CharField(max_length=100, blank=True, null=True, verbose_name="OS")
    logiciels = models.TextField(blank=True, null=True, verbose_name="Logiciels")
    fournisseur = models.CharField(max_length=150, blank=True, null=True, verbose_name="Fournisseur")
    nom_materiel = models.CharField(max_length=100, blank=True, null=True, verbose_name="Nom Matériel")
    date_achat = models.DateField(blank=True, null=True, verbose_name="Date d'achat")
    contrat = models.CharField(max_length=150, blank=True, null=True, verbose_name="Contrat")
    # NOTE : ces champs accessoires (téléphonie/réseau) restent affichés comme
    # colonnes sur CHAQUE matériel (PC, téléphone...), tout en pouvant AUSSI
    # être suivis comme des matériels indépendants à part entière (GSM, Carte
    # SIM, Modem... restent des valeurs valides de "Type de Poste") si on
    # souhaite les tracer individuellement.
    n_tel = models.CharField(max_length=30, blank=True, null=True, verbose_name="N° Téléphone")
    n_orange = models.CharField(max_length=30, blank=True, null=True, verbose_name="N° Orange")
    gsm = models.CharField(max_length=30, blank=True, null=True, verbose_name="GSM")
    telephone_fixe = models.CharField(max_length=30, blank=True, null=True, verbose_name="Téléphone Fixe")
    puce_presente = models.BooleanField(default=True, verbose_name="Puce présente")
    modem_fonctionnel = models.BooleanField(default=True, verbose_name="Modem fonctionnel")
    pc_fonctionnel = models.BooleanField(default=True, verbose_name="PC fonctionnel")
    numero_identifiant = models.CharField(
        max_length=50, blank=True, null=True, verbose_name="N° / Identifiant",
        help_text="Numéro de ligne, IMEI, ICCID... selon le type de matériel.",
    )
    secteur = models.CharField(max_length=100, blank=True, null=True, verbose_name="Secteur")
    date_transfert = models.DateTimeField(blank=True, null=True, verbose_name="Date de transfert")
    garantie = models.CharField(max_length=100, blank=True, null=True, verbose_name="Garantie")
    etat = models.CharField(max_length=20, choices=ETAT_CHOICES, default="disponible", verbose_name="État")
    origine = models.CharField(
        max_length=20, choices=ORIGINE_CHOICES, blank=True, null=True,
        verbose_name="Origine (Neuf / Occasion / Première main)",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "materiels"
        ordering = ["-created_at"]
        verbose_name = "Matériel"
        verbose_name_plural = "Inventaire matériel"

    def __str__(self):
        return f"{self.code_interne} — {self.type_poste} ({self.utilisateur or 'non affecté'})"


class HistoriqueMateriel(models.Model):

    materiel = models.ForeignKey(
        Materiel, on_delete=models.CASCADE, related_name="historique_attribution"
    )
    utilisateur = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="historique_materiels",
    )
    date_debut = models.DateTimeField(auto_now_add=True)
    date_fin = models.DateTimeField(blank=True, null=True)
    commentaire = models.CharField(max_length=255, blank=True, null=True)
    effectue_par = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="transferts_effectues",
    )

    class Meta:
        db_table = "historique_materiels"
        ordering = ["-date_debut"]
        verbose_name = "Historique d'attribution"
        verbose_name_plural = "Historiques d'attribution"

    def __str__(self):
        who = self.utilisateur.username if self.utilisateur else "non affecté"
        return f"{self.materiel.code_interne} → {who} (depuis {self.date_debut:%d/%m/%Y})"


class DepartUtilisateur(models.Model):

    MOTIF_CHOICES = [
        ("demission", "Démission"),
        ("retrait", "Retrait"),
    ]

    utilisateur = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="departs"
    )
    motif = models.CharField(max_length=20, choices=MOTIF_CHOICES)
    date_depart = models.DateTimeField(auto_now_add=True)
    commentaire = models.CharField(max_length=255, blank=True, null=True)
    effectue_par = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="departs_traites",
    )

    class Meta:
        db_table = "departs_utilisateurs"
        ordering = ["-date_depart"]
        verbose_name = "Départ utilisateur"
        verbose_name_plural = "Départs utilisateurs"

    def __str__(self):
        return f"Départ de {self.utilisateur} ({self.get_motif_display()}) le {self.date_depart:%d/%m/%Y}"


class MaterielRetourDepart(models.Model):

    ACCESSOIRE_CHOICES = [
        ("n_tel", "N° Téléphone"),
        ("n_orange", "N° Orange"),
        ("gsm", "GSM"),
        ("telephone_fixe", "Téléphone Fixe"),
    ]

    depart = models.ForeignKey(
        DepartUtilisateur, on_delete=models.CASCADE, related_name="materiels"
    )
    materiel = models.ForeignKey(
        Materiel, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="retours_depart",
    )
    code_interne_snapshot = models.CharField(max_length=50, blank=True, null=True)
    nom_materiel_snapshot = models.CharField(max_length=100, blank=True, null=True)
    type_poste_snapshot = models.CharField(max_length=100, blank=True, null=True)
    retourne = models.BooleanField(default=False)

    # Un même matériel peut porter plusieurs "accessoires" (N° Tél, N° Orange,
    # GSM, Téléphone Fixe) qui doivent pouvoir être cochés retournés/non
    # retournés INDÉPENDAMMENT du matériel principal (ex : la puce/le numéro
    # est rendue mais pas le PC, ou l'inverse). Si champ_accessoire est vide,
    # cette ligne concerne le matériel lui-même.
    champ_accessoire = models.CharField(
        max_length=20, choices=ACCESSOIRE_CHOICES, blank=True, null=True,
        verbose_name="Accessoire concerné",
    )
    valeur_accessoire_snapshot = models.CharField(max_length=50, blank=True, null=True)

    class Meta:
        db_table = "materiels_retour_depart"
        verbose_name = "Retour de matériel (départ)"
        verbose_name_plural = "Retours de matériel (départs)"

    def __str__(self):
        libelle = self.get_champ_accessoire_display() if self.champ_accessoire else self.code_interne_snapshot
        return f"{libelle} — {'retourné' if self.retourne else 'non retourné'}"
class HistoriqueMaintenance(models.Model):
    """
    Historique de maintenance du matériel informatique. Une entrée est créée
    automatiquement chaque fois qu'un matériel passe à l'état "Hors service"
    ou "En réparation", et clôturée (date_fin renseignée) lorsqu'il redevient
    fonctionnel (action "Réparé").
    """
    materiel = models.ForeignKey(
        Materiel, on_delete=models.CASCADE, related_name="historique_pannes"
    )
    code_interne_snapshot = models.CharField(max_length=50, blank=True, null=True)
    type_poste_snapshot = models.CharField(max_length=100, blank=True, null=True)
    marque_snapshot = models.CharField(max_length=100, blank=True, null=True)
    utilisateur_snapshot = models.CharField(max_length=150, blank=True, null=True)
    departement_snapshot = models.CharField(max_length=100, blank=True, null=True)

    date_panne = models.DateTimeField(auto_now_add=True)
    date_reparation = models.DateTimeField(blank=True, null=True)
    signale_par = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="pannes_signalees",
    )
    repare_par = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="pannes_reparees",
    )
    commentaire = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        db_table = "historique_pannes"
        ordering = ["-date_panne"]
        verbose_name = "Historique de maintenance"
        verbose_name_plural = "Historique de maintenance"

    def __str__(self):
        statut = "réparé" if self.date_reparation else "en maintenance"
        return f"{self.code_interne_snapshot} — {statut} (depuis {self.date_panne:%d/%m/%Y})"