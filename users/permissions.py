from rest_framework.permissions import SAFE_METHODS, BasePermission

MODERATOR_GROUP = "Moderators"


def is_moderator(user):
    return user.is_authenticated and user.groups.filter(name=MODERATOR_GROUP).exists()


class IsModerator(BasePermission):
    """Проверяет принадлежность пользователя к группе модераторов."""

    message = "Действие доступно только модераторам."

    def has_permission(self, request, view):
        return is_moderator(request.user)

    def has_object_permission(self, request, view, obj):
        return is_moderator(request.user)


class IsOwner(BasePermission):
    """Проверяет, является ли пользователь владельцем объекта."""

    message = "Вы не являетесь владельцем объекта."

    def has_object_permission(self, request, view, obj):
        return obj.owner_id == request.user.pk


class IsSelfOrReadOnly(BasePermission):
    """Разрешает просмотр профилей и изменение только своего профиля."""

    message = "Вы можете изменять или удалять только свой профиль."

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True

        return obj.pk == request.user.pk
