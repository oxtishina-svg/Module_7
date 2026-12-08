from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from lms.models import Course
from users.models import Payment
from users.services import StripeServiceError


class StripePaymentTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email="buyer@example.com",
            password="TestPassword123!",
        )

        self.other = get_user_model().objects.create_user(
            email="otherbuyer@example.com",
            password="TestPassword123!",
        )

        self.course = Course.objects.create(
            title="Python",
            description="Python course",
            owner=self.user,
            price=10,
        )

        self.client.force_authenticate(user=self.user)
        self.url = "/api/users/payments/checkout/"

    @patch("users.payment_views.create_stripe_session")
    @patch("users.payment_views.create_stripe_price")
    @patch("users.payment_views.create_stripe_product")
    def test_checkout(self, product, price, session):
        product.return_value = {"id": "prod_test"}
        price.return_value = {"id": "price_test"}
        session.return_value = {
            "id": "cs_test",
            "url": "https://checkout.stripe.com/test",
        }

        response = self.client.post(
            self.url,
            {"course_id": self.course.pk},
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        payment = Payment.objects.get(pk=response.data["id"])

        self.assertEqual(payment.user, self.user)
        self.assertEqual(payment.course, self.course)
        self.assertEqual(payment.amount, 10)
        self.assertEqual(payment.status, "pending")
        self.assertEqual(payment.currency, "usd")
        self.assertEqual(payment.stripe_product_id, "prod_test")
        self.assertEqual(payment.stripe_price_id, "price_test")
        self.assertEqual(payment.stripe_session_id, "cs_test")
        self.assertTrue(payment.payment_url)

        price.assert_called_once_with("prod_test", self.course.price)
        session.assert_called_once_with("price_test")

    @patch("users.payment_views.create_stripe_product")
    def test_stripe_error(self, product):
        product.side_effect = StripeServiceError("Stripe error")

        response = self.client.post(
            self.url,
            {"course_id": self.course.pk},
            format="json",
        )

        self.assertEqual(response.status_code, 502)
        self.assertFalse(Payment.objects.exists())

    def test_invalid_course(self):
        response = self.client.post(
            self.url,
            {"course_id": 999999},
            format="json",
        )

        self.assertEqual(response.status_code, 404)

    def test_invalid_data(self):
        response = self.client.post(
            self.url,
            {"course_id": -1},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_unauthenticated(self):
        self.client.force_authenticate(user=None)

        response = self.client.post(
            self.url,
            {"course_id": self.course.pk},
            format="json",
        )

        self.assertEqual(response.status_code, 401)

    def create_payment(self):
        return Payment.objects.create(
            user=self.user,
            course=self.course,
            amount=10,
            currency="usd",
            payment_date=timezone.now(),
            payment_method=Payment.PaymentMethod.STRIPE,
            status="pending",
            stripe_session_id="cs_test",
        )

    @patch("users.payment_views.retrieve_stripe_session")
    def test_payment_status(self, retrieve):
        payment = self.create_payment()

        retrieve.return_value = {
            "status": "complete",
            "payment_status": "paid",
        }

        response = self.client.post(f"/api/users/payments/{payment.pk}/status/")

        self.assertEqual(response.status_code, 200)

        payment.refresh_from_db()
        self.assertEqual(payment.status, "paid")

    @patch("users.payment_views.retrieve_stripe_session")
    def test_expired_payment(self, retrieve):
        payment = self.create_payment()

        retrieve.return_value = {
            "status": "expired",
            "payment_status": "unpaid",
        }

        response = self.client.post(f"/api/users/payments/{payment.pk}/status/")

        self.assertEqual(response.status_code, 200)

        payment.refresh_from_db()
        self.assertEqual(payment.status, "expired")

    def test_other_user_payment(self):
        payment = self.create_payment()

        self.client.force_authenticate(user=self.other)

        response = self.client.post(f"/api/users/payments/{payment.pk}/status/")

        self.assertEqual(response.status_code, 404)

    def test_swagger_schema(self):
        self.client.force_authenticate(user=None)

        response = self.client.get("/api/schema/")

        self.assertEqual(response.status_code, 200)
