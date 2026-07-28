from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

router = DefaultRouter()
router.register(r"users", views.UserViewSet, basename="user")
router.register(r"departements", views.DepartementViewSet, basename="departement")
router.register(r"tickets", views.TicketViewSet, basename="ticket")
router.register(r"categories", views.CategorieViewSet, basename="categorie")
router.register(r"materiels", views.MaterielViewSet, basename="materiel")
router.register(r"types-poste", views.TypePosteViewSet, basename="type-poste")
router.register(r"systemes-exploitation", views.SystemeExploitationViewSet, basename="systeme-exploitation")
router.register(r"departs", views.DepartUtilisateurViewSet, basename="depart")
router.register(r"notifications", views.NotificationViewSet, basename="notification")

urlpatterns = [
    path("", include(router.urls)),
    path("auth/login/", views.LoginView.as_view(), name="login"),
    path("auth/forgot-password/", views.ForgotPasswordView.as_view(), name="forgot_password"),
    path("auth/reset-password/", views.ResetPasswordView.as_view(), name="reset_password"),

    path("auth/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("statistiques/", views.StatistiquesView.as_view(), name="statistiques"),
]
