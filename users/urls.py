from django.urls import path

from users.views import (
    PaymentListAPIView,
    UserCreateAPIView,
    UserListAPIView,
    UserUpdateAPIView,
)

app_name = "users"

urlpatterns = [
    path(
        "",
        UserListAPIView.as_view(),
        name="user_list",
    ),
    path(
        "register/",
        UserCreateAPIView.as_view(),
        name="user_register",
    ),
    path(
        "payments/",
        PaymentListAPIView.as_view(),
        name="payment_list",
    ),
    path(
        "<int:pk>/",
        UserUpdateAPIView.as_view(),
        name="user_update",
    ),
]
