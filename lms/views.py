from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import generics, serializers, status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from lms.models import Course, Lesson, Subscription
from lms.paginators import LMSPagination
from lms.serializers import CourseSerializer, LessonSerializer, SubscriptionSerializer
from users.permissions import IsModerator, IsOwner, is_moderator


class OwnerQuerySetMixin:
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user

        if not user.is_authenticated:
            return queryset.none()

        if is_moderator(user):
            return queryset

        return queryset.filter(owner=user)


class ProtectedDeleteMixin:
    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)

        except ProtectedError:
            return Response(
                {"detail": ("Нельзя удалить объект, " "с которым связаны платежи.")},
                status=status.HTTP_409_CONFLICT,
            )


class CourseViewSet(
    ProtectedDeleteMixin,
    OwnerQuerySetMixin,
    viewsets.ModelViewSet,
):
    queryset = Course.objects.all()
    serializer_class = CourseSerializer
    pagination_class = LMSPagination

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
                    )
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
    pagination_class = LMSPagination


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


class SubscriptionAPIView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Подписка или отписка от курса",
        request=SubscriptionSerializer,
        responses={
            200: inline_serializer(
                name="SubscriptionResponse",
                fields={
                    "message": serializers.CharField(),
                    "is_subscribed": serializers.BooleanField(),
                },
            ),
            400: OpenApiResponse(description="Некорректные данные"),
            401: OpenApiResponse(description="Требуется авторизация"),
            404: OpenApiResponse(description="Курс не найден"),
        },
    )
    def post(self, request, *args, **kwargs):
        serializer = SubscriptionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        course = get_object_or_404(
            Course,
            pk=serializer.validated_data["course_id"],
        )

        subscription, created = Subscription.objects.get_or_create(
            user=request.user,
            course=course,
        )

        if created:
            message = "Подписка добавлена"
        else:
            subscription.delete()
            message = "Подписка удалена"

        return Response(
            {
                "message": message,
                "is_subscribed": created,
            },
            status=status.HTTP_200_OK,
        )
