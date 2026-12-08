from django.contrib.auth import authenticate
from rest_framework import status
from rest_framework.test import APITestCase

from users.models import User


class UserAPITestCase(APITestCase):

    def setUp(self):
        self.password = "TestPassword123!"

        self.user = User.objects.create_user(
            email="student@example.com",
            password=self.password,
            first_name="Test",
            last_name="Student",
            city="Saint Petersburg",
        )

        self.other = User.objects.create_user(
            email="other@example.com",
            password=self.password,
            first_name="Other",
            last_name="User",
        )

        self.register_url = "/api/users/register/"
        self.token_url = "/api/token/"
        self.refresh_url = "/api/token/refresh/"
        self.profile_url = f"/api/users/{self.user.pk}/"
        self.other_profile_url = f"/api/users/{self.other.pk}/"

    def test_create_user(self):
        self.assertEqual(self.user.email, "student@example.com")
        self.assertTrue(self.user.check_password(self.password))
        self.assertFalse(self.user.is_staff)

    def test_create_superuser(self):
        admin = User.objects.create_superuser(
            email="admin@example.com",
            password=self.password,
        )

        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)

    def test_authenticate_by_email(self):
        user = authenticate(
            email=self.user.email,
            password=self.password,
        )

        self.assertEqual(user, self.user)

    def test_registration(self):
        response = self.client.post(
            self.register_url,
            {
                "email": "new@example.com",
                "password": "StrongPassword2026!",
                "first_name": "New",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        user = User.objects.get(email="new@example.com")

        self.assertTrue(user.check_password("StrongPassword2026!"))

        self.assertNotIn("password", response.data)

    def test_duplicate_registration(self):
        response = self.client.post(
            self.register_url,
            {
                "email": self.user.email,
                "password": "StrongPassword2026!",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_duplicate_email_different_case(self):
        response = self.client.post(
            self.register_url,
            {
                "email": self.user.email.upper(),
                "password": "StrongPassword2026!",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_weak_password_registration(self):
        response = self.client.post(
            self.register_url,
            {
                "email": "new@example.com",
                "password": "123",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_registration_cannot_grant_admin_rights(self):
        response = self.client.post(
            self.register_url,
            {
                "email": "new@example.com",
                "password": "StrongPassword2026!",
                "is_staff": True,
                "is_superuser": True,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        user = User.objects.get(email="new@example.com")

        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_token_obtain(self):
        response = self.client.post(
            self.token_url,
            {
                "email": self.user.email,
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_invalid_credentials(self):
        response = self.client.post(
            self.token_url,
            {
                "email": self.user.email,
                "password": "WrongPassword",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_token_refresh(self):
        tokens = self.client.post(
            self.token_url,
            {
                "email": self.user.email,
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(tokens.status_code, status.HTTP_200_OK)

        response = self.client.post(
            self.refresh_url,
            {"refresh": tokens.data["refresh"]},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")

        profile = self.client.get(self.profile_url)

        self.assertEqual(profile.status_code, status.HTTP_200_OK)

    def test_access_with_jwt(self):
        tokens = self.client.post(
            self.token_url,
            {
                "email": self.user.email,
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(tokens.status_code, status.HTTP_200_OK)

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens.data['access']}")

        response = self.client.get(self.profile_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_invalid_token(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer invalid-token")

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_unauthenticated_profile(self):
        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_user_list(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get("/api/users/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)

        for profile in response.data:
            self.assertNotIn("password", profile)
            self.assertNotIn("last_name", profile)
            self.assertNotIn("payments", profile)

    def test_own_profile(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get(self.profile_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["email"], self.user.email)
        self.assertIn("payments", response.data)
        self.assertIn("last_name", response.data)
        self.assertNotIn("password", response.data)

    def test_other_profile(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get(self.other_profile_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["first_name"], "Other")

        private_fields = (
            "password",
            "last_name",
            "payments",
            "email",
            "phone",
        )

        for field in private_fields:
            self.assertNotIn(field, response.data)

    def test_update_own_profile(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.patch(
            self.profile_url,
            {"city": "Manchester"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.user.refresh_from_db()
        self.assertEqual(self.user.city, "Manchester")

    def test_update_other_profile_forbidden(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.patch(
            self.other_profile_url,
            {"first_name": "Changed"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_update_password(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.patch(
            self.profile_url,
            {"password": "NewStrongPassword2026!"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.user.refresh_from_db()

        self.assertTrue(self.user.check_password("NewStrongPassword2026!"))

        self.assertNotIn("password", response.data)

    def test_cannot_grant_admin_rights(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.patch(
            self.profile_url,
            {
                "is_staff": True,
                "is_superuser": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.user.refresh_from_db()

        self.assertFalse(self.user.is_staff)
        self.assertFalse(self.user.is_superuser)

    def test_delete_other_profile_forbidden(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.delete(self.other_profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_delete_own_profile(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.delete(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())

        self.client.force_authenticate(user=None)

        response = self.client.post(
            self.token_url,
            {
                "email": self.user.email,
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
