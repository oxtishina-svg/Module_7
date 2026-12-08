from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from lms.models import Course
from users.models import Payment
from users.payment_serializers import CheckoutSerializer, StripePaymentSerializer
from users.services import (
    StripeServiceError,
    create_stripe_price,
    create_stripe_product,
    create_stripe_session,
    retrieve_stripe_session,
)


class CheckoutAPIView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Создание платежа Stripe",
        description="Создаёт продукт, цену и ссылку на оплату курса.",
        request=CheckoutSerializer,
        responses={
            201: StripePaymentSerializer,
            400: OpenApiResponse(description="Некорректные данные или цена"),
            401: OpenApiResponse(description="Требуется авторизация"),
            404: OpenApiResponse(description="Курс не найден"),
            502: OpenApiResponse(description="Ошибка Stripe"),
        },
    )
    def post(self, request):
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        course = get_object_or_404(
            Course,
            pk=serializer.validated_data["course_id"],
        )

        if course.price < 0.50:
            return Response(
                {"detail": "Некорректная цена курса."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            product = create_stripe_product(course)
            price = create_stripe_price(product["id"], course.price)
            session = create_stripe_session(price["id"])

            product_id = product["id"]
            price_id = price["id"]
            session_id = session["id"]
            payment_url = session["url"]

            if not all((product_id, price_id, session_id, payment_url)):
                raise StripeServiceError("Неполный ответ Stripe.")

        except (StripeServiceError, KeyError):
            return Response(
                {"detail": "Не удалось создать платёж Stripe."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        payment = Payment.objects.create(
            user=request.user,
            course=course,
            amount=course.price,
            currency="usd",
            payment_method=Payment.PaymentMethod.STRIPE,
            payment_date=timezone.now(),
            status="pending",
            stripe_product_id=product_id,
            stripe_price_id=price_id,
            stripe_session_id=session_id,
            payment_url=payment_url,
        )

        return Response(
            StripePaymentSerializer(payment).data,
            status=status.HTTP_201_CREATED,
        )


class PaymentStatusAPIView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Проверка статуса платежа Stripe",
        description="Получает актуальный статус и обновляет платёж.",
        request=None,
        responses={
            200: StripePaymentSerializer,
            401: OpenApiResponse(description="Требуется авторизация"),
            404: OpenApiResponse(description="Платёж не найден"),
            502: OpenApiResponse(description="Ошибка Stripe"),
        },
    )
    def post(self, request, pk):
        payment = get_object_or_404(
            Payment,
            pk=pk,
            user=request.user,
            payment_method=Payment.PaymentMethod.STRIPE,
        )

        try:
            session = retrieve_stripe_session(payment.stripe_session_id)
        except StripeServiceError:
            return Response(
                {"detail": "Не удалось проверить платёж."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        if session.get("payment_status") == "paid":
            payment.status = "paid"
        elif payment.status != "paid":
            if session.get("status") == "expired":
                payment.status = "expired"
            else:
                payment.status = "pending"

        payment.save(update_fields=["status"])

        return Response(StripePaymentSerializer(payment).data)
