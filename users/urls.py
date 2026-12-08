from django.urls import path

from users.payment_views import CheckoutAPIView, PaymentStatusAPIView
from users.views import (
    PaymentListAPIView,
    UserCreateAPIView,
    UserListAPIView,
    UserUpdateAPIView,
)

app_name = "users"

urlpatterns = [
    path("", UserListAPIView.as_view(), name="user_list"),
    path("register/", UserCreateAPIView.as_view(), name="user_register"),
    path("payments/", PaymentListAPIView.as_view(), name="payment_list"),
    path(
        "payments/checkout/",
        CheckoutAPIView.as_view(),
        name="payment_checkout",
    ),
    path(
        "payments/<int:pk>/status/",
        PaymentStatusAPIView.as_view(),
        name="payment_status",
    ),
    path("<int:pk>/", UserUpdateAPIView.as_view(), name="user_update"),
]
