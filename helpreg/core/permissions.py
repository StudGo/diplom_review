from rest_framework.permissions import BasePermission, SAFE_METHODS

def user_in_group(user, group_name: str) -> bool:
    return user and user.is_authenticated and user.groups.filter(name=group_name).exists()

class IsAdmin(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and (request.user.is_superuser or user_in_group(request.user, "admin"))

class IsModerator(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and (user_in_group(request.user, "moderator") or user_in_group(request.user, "admin") or request.user.is_superuser)

class IsAnalyst(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and (user_in_group(request.user, "analyst") or user_in_group(request.user, "admin") or request.user.is_superuser)

class ModeratorWriteOtherwiseReadOnly(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return request.user.is_authenticated
        return IsModerator().has_permission(request, view)
