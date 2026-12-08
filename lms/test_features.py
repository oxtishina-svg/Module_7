from django.contrib.auth.models import Group
from rest_framework import status
from rest_framework.test import APITestCase

from lms.models import Course, Lesson, Subscription
from users.models import User
from users.permissions import MODERATOR_GROUP


class LMSFeaturesTestCase(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            email="student@example.com",
            password="TestPassword123!",
        )

        self.other = User.objects.create_user(
            email="other@example.com",
            password="TestPassword123!",
        )

        self.moderator = User.objects.create_user(
            email="moderator@example.com",
            password="TestPassword123!",
        )

        group = Group.objects.create(name=MODERATOR_GROUP)
        self.moderator.groups.add(group)

        self.course = Course.objects.create(
            title="Python",
            description="Курс Python",
            owner=self.user,
        )

        self.lesson = Lesson.objects.create(
            title="Django",
            description="Урок Django",
            video_url="https://www.youtube.com/watch?v=test",
            course=self.course,
            owner=self.user,
        )

        self.client.force_authenticate(user=self.user)

        self.subscription_url = "/api/subscriptions/"
        self.course_url = f"/api/courses/{self.course.pk}/"

    def test_youtube_url_allowed(self):
        response = self.client.post(
            "/api/lessons/create/",
            {
                "title": "Новый урок",
                "description": "Описание",
                "video_url": "https://www.youtube.com/watch?v=test",
                "course": self.course.pk,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

    def test_external_urls_forbidden(self):
        urls = [
            "https://example.com/video",
            "https://youtube.com.example.com/video",
            "https://notyoutube.com/video",
        ]

        for url in urls:
            with self.subTest(url=url):
                response = self.client.post(
                    "/api/lessons/create/",
                    {
                        "title": "Новый урок",
                        "description": "Описание",
                        "video_url": url,
                        "course": self.course.pk,
                    },
                    format="json",
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )

                self.assertIn("video_url", response.data)

    def test_external_url_in_lesson_update(self):
        response = self.client.patch(
            f"/api/lessons/{self.lesson.pk}/update/",
            {"video_url": "https://example.com/video"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_external_url_in_course_description(self):
        response = self.client.post(
            "/api/courses/",
            {
                "title": "Новый курс",
                "description": "Материалы: https://example.com",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_subscription_toggle(self):
        response = self.client.post(
            self.subscription_url,
            {"course_id": self.course.pk},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["is_subscribed"])

        self.assertTrue(
            Subscription.objects.filter(
                user=self.user,
                course=self.course,
            ).exists()
        )

        course_response = self.client.get(self.course_url)

        self.assertEqual(
            course_response.status_code,
            status.HTTP_200_OK,
        )
        self.assertTrue(course_response.data["is_subscribed"])

        response = self.client.post(
            self.subscription_url,
            {"course_id": self.course.pk},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data["is_subscribed"])

        self.assertFalse(
            Subscription.objects.filter(
                user=self.user,
                course=self.course,
            ).exists()
        )

        course_response = self.client.get(self.course_url)
        self.assertFalse(course_response.data["is_subscribed"])

    def test_subscription_invalid_data(self):
        for data in ({}, {"course_id": "abc"}, {"course_id": -1}):
            with self.subTest(data=data):
                response = self.client.post(
                    self.subscription_url,
                    data,
                    format="json",
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )

    def test_subscription_nonexistent_course(self):
        response = self.client.post(
            self.subscription_url,
            {"course_id": 999999},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_subscription_unauthenticated(self):
        self.client.force_authenticate(user=None)

        response = self.client.post(
            self.subscription_url,
            {"course_id": self.course.pk},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_subscriptions_are_independent(self):
        for user in (self.user, self.other, self.moderator):
            self.client.force_authenticate(user=user)

            response = self.client.post(
                self.subscription_url,
                {"course_id": self.course.pk},
                format="json",
            )

            self.assertEqual(
                response.status_code,
                status.HTTP_200_OK,
            )
            self.assertTrue(response.data["is_subscribed"])

        self.assertEqual(
            Subscription.objects.filter(
                course=self.course,
            ).count(),
            3,
        )

        self.client.force_authenticate(user=self.other)

        response = self.client.post(
            self.subscription_url,
            {"course_id": self.course.pk},
            format="json",
        )

        self.assertFalse(response.data["is_subscribed"])

        self.assertEqual(
            Subscription.objects.filter(
                course=self.course,
            ).count(),
            2,
        )

    def test_course_pagination(self):
        Course.objects.create(
            title="Второй курс",
            description="Описание",
            owner=self.user,
        )

        response = self.client.get(
            "/api/courses/",
            {"page_size": 1},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertIsNotNone(response.data["next"])

    def test_lesson_pagination(self):
        Lesson.objects.create(
            title="Второй урок",
            description="Описание",
            video_url="https://www.youtube.com/watch?v=test2",
            course=self.course,
            owner=self.user,
        )

        response = self.client.get(
            "/api/lessons/",
            {"page_size": 1},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertIsNotNone(response.data["next"])
