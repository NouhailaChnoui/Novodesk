from rest_framework import permissions


class IsAdmin(permissions.BasePermission):

    message = "Seul l'Administrateur peut effectuer cette action."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and (request.user.role == "admin" or request.user.is_superuser)
        )


class IsAdminOrReadOnly(permissions.BasePermission):

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.role == "admin" or request.user.is_superuser


class IsTechnicien(permissions.BasePermission):
    message = "Seul un Technicien IT peut effectuer cette action."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == "technicien"
        )
