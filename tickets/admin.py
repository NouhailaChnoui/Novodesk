from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import (
    Categorie, Commentaire, Departement, DepartUtilisateur, HistoriqueMaintenance,
    HistoriqueMateriel, HistoriqueTicket, Materiel, MaterielRetourDepart,
    Notification, SystemeExploitation, Ticket, TypePoste, User,
)


@admin.register(Departement)
class DepartementAdmin(admin.ModelAdmin):
    list_display = ("nom", "telephone_local", "created_at")
    search_fields = ("nom",)


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ("username", "email", "first_name", "last_name", "role", "departement", "is_active")
    list_filter = ("role", "departement", "is_active")
    fieldsets = UserAdmin.fieldsets + (
        ("Informations NovoDesk", {"fields": ("role", "telephone", "departement", "avatar")}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Informations NovoDesk", {"fields": ("role", "telephone", "departement", "avatar")}),
    )


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("id", "titre", "statut", "priorite", "createur", "technicien", "validation_demandee", "created_at")
    list_filter = ("statut", "priorite", "validation_demandee")
    search_fields = ("titre", "description")


@admin.register(Materiel)
class MaterielAdmin(admin.ModelAdmin):
    list_display = ("code_interne", "type_poste", "marque", "utilisateur", "departement", "nom_materiel", "etat")
    list_filter = ("type_poste", "departement", "marque", "etat")
    search_fields = ("code_interne", "nom_materiel", "marque")


admin.site.register(Categorie)
admin.site.register(HistoriqueMateriel)
admin.site.register(TypePoste)
admin.site.register(SystemeExploitation)
admin.site.register(DepartUtilisateur)
admin.site.register(MaterielRetourDepart)
admin.site.register(HistoriqueMaintenance)
admin.site.register(Commentaire)
admin.site.register(Notification)
admin.site.register(HistoriqueTicket)
