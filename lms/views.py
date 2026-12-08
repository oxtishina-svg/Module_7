from django.db.models.deletion import ProtectedError
from rest_framework import generics, status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from lms.models import Course, Lesson
from lms.serializers import CourseSerializer, LessonSerializer
from users.permissions import IsModerator, IsOwner, is_moderator


class OwnerQuerySetMixin:
    """Ограничивает выборку объектов для обычных пользователей."""

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user

        if not user.is_authenticated:
            return queryset.none()

        if is_moderator(user):
            return queryset

        return queryset.filter(owner=user)


class ProtectedDeleteMixin:
    """Обрабатывает попытку удаления оплаченного объекта."""

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)

        except ProtectedError:
            return Response(
                {
                    "detail": ("Нельзя удалить объект, " "с которым связаны платежи."),
                },
                status=status.HTTP_409_CONFLICT,
            )


class CourseViewSet(
    ProtectedDeleteMixin,
    OwnerQuerySetMixin,
    viewsets.ModelViewSet,
):
    queryset = Course.objects.all()
    serializer_class = CourseSerializer

    def get_permissions(self):
        if self.action == "create":
            permission_classes = [
                IsAuthenticated,
                ~IsModerator,
            ]

        elif self.action == "destroy":
            permission_classes = [
                IsAuthenticated,
                ~IsModerator,
                IsOwner,
            ]

        elif self.action in (
            "retrieve",
            "update",
            "partial_update",
        ):
            permission_classes = [
                IsAuthenticated,
                IsModerator | IsOwner,
            ]

        else:
            permission_classes = [IsAuthenticated]

        return [permission() for permission in permission_classes]

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    def destroy(self, request, *args, **kwargs):
        course = self.get_object()

        if course.lessons.exclude(owner=request.user).exists():
            return Response(
                {
                    "detail": (
                        "Нельзя удалить курс, содержащий " "уроки другого владельца."
                    ),
                },
                status=status.HTTP_409_CONFLICT,
            )

        return super().destroy(request, *args, **kwargs)


class LessonCreateAPIView(generics.CreateAPIView):
    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer

    permission_classes = [
        IsAuthenticated,
        ~IsModerator,
    ]

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class LessonListAPIView(
    OwnerQuerySetMixin,
    generics.ListAPIView,
):
    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer

    permission_classes = [IsAuthenticated]


class LessonRetrieveAPIView(
    OwnerQuerySetMixin,
    generics.RetrieveAPIView,
):
    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer

    permission_classes = [
        IsAuthenticated,
        IsModerator | IsOwner,
    ]


class LessonUpdateAPIView(
    OwnerQuerySetMixin,
    generics.UpdateAPIView,
):
    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer

    permission_classes = [
        IsAuthenticated,
        IsModerator | IsOwner,
    ]


class LessonDestroyAPIView(
    ProtectedDeleteMixin,
    OwnerQuerySetMixin,
    generics.DestroyAPIView,
):
    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer

    permission_classes = [
        IsAuthenticated,
        ~IsModerator,
        IsOwner,
    ]
