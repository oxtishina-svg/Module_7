from django.db import IntegrityError, transaction
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, serializers
from rest_framework.filters import OrderingFilter
from rest_framework.permissions import AllowAny, IsAuthenticated

from users.filters import PaymentFilter
from users.models import Payment, User
from users.permissions import IsSelfOrReadOnly
from users.serializers import (
    PaymentSerializer,
    PublicUserSerializer,
    UserRegistrationSerializer,
    UserSerializer,
)


class UserCreateAPIView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserRegistrationSerializer

    permission_classes = [AllowAny]

    def perform_create(self, serializer):
        try:
            with transaction.atomic():
                serializer.save()

        except IntegrityError:
            raise serializers.ValidationError(
                {"email": "Не удалось зарегистрировать пользователя."}
            )


class UserListAPIView(generics.ListAPIView):
    queryset = User.objects.all()
    serializer_class = PublicUserSerializer

    permission_classes = [IsAuthenticated]


class UserUpdateAPIView(generics.RetrieveUpdateDestroyAPIView):
    queryset = User.objects.all()

    permission_classes = [
        IsAuthenticated,
        IsSelfOrReadOnly,
    ]

    def get_serializer_class(self):
        if self.request.method == "GET":
            if str(self.request.user.pk) != str(self.kwargs.get("pk")):
                return PublicUserSerializer

        return UserSerializer

    def perform_update(self, serializer):
        try:
            with transaction.atomic():
                serializer.save()

        except IntegrityError:
            raise serializers.ValidationError(
                {"email": "Не удалось обновить данные пользователя."}
            )


class PaymentListAPIView(generics.ListAPIView):
    queryset = Payment.objects.select_related(
        "user",
        "course",
        "lesson",
    )

    serializer_class = PaymentSerializer

    permission_classes = [IsAuthenticated]

    filter_backends = (
        DjangoFilterBackend,
        OrderingFilter,
    )

    filterset_class = PaymentFilter

    ordering_fields = ("payment_date",)

    ordering = ("-payment_date",)

    def get_queryset(self):
        user = self.request.user

        if not user.is_authenticated:
            return self.queryset.none()

        return self.queryset.filter(user=user)
