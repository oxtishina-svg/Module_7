from django.contrib.auth.models import Group
from rest_framework import status
from rest_framework.test import APITestCase

from lms.models import Course, Lesson
from users.models import User
from users.permissions import MODERATOR_GROUP


class LMSAPITestCase(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            email="owner@example.com",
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
            title="Python Backend",
            description="Тестовый курс",
            owner=self.user,
        )

        self.other_course = Course.objects.create(
            title="Чужой курс",
            description="Тестовый курс",
            owner=self.other,
        )

        self.lesson = Lesson.objects.create(
            title="Django REST Framework",
            description="Тестовый урок",
            video_url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            course=self.course,
            owner=self.user,
        )

        self.other_lesson = Lesson.objects.create(
            title="Чужой урок",
            description="Тестовый урок",
            video_url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            course=self.other_course,
            owner=self.other,
        )

        self.course_url = "/api/courses/"
        self.lesson_url = "/api/lessons/"

        self.client.force_authenticate(user=self.user)

    def test_unauthenticated_access(self):
        self.client.force_authenticate(user=None)

        for url in (self.course_url, self.lesson_url):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(
                    response.status_code,
                    status.HTTP_401_UNAUTHORIZED,
                )

    def test_course_list(self):
        response = self.client.get(self.course_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["id"], self.course.pk)

    def test_course_retrieve(self):
        response = self.client.get(f"{self.course_url}{self.course.pk}/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["title"], self.course.title)

    def test_course_create(self):
        response = self.client.post(
            self.course_url,
            {
                "title": "Новый курс",
                "description": "Описание курса",
                "owner": self.other.pk,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        course = Course.objects.get(pk=response.data["id"])
        self.assertEqual(course.owner, self.user)

    def test_course_update(self):
        response = self.client.put(
            f"{self.course_url}{self.course.pk}/",
            {
                "title": "Обновлённый курс",
                "description": "Новое описание",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.course.refresh_from_db()
        self.assertEqual(self.course.title, "Обновлённый курс")

    def test_course_partial_update(self):
        response = self.client.patch(
            f"{self.course_url}{self.course.pk}/",
            {
                "title": "Новое название",
                "owner": self.other.pk,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.course.refresh_from_db()
        self.assertEqual(self.course.title, "Новое название")
        self.assertEqual(self.course.owner, self.user)

    def test_course_delete(self):
        response = self.client.delete(f"{self.course_url}{self.course.pk}/")

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(Course.objects.filter(pk=self.course.pk).exists())

    def test_course_cascade_delete(self):
        response = self.client.delete(f"{self.course_url}{self.course.pk}/")

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(Lesson.objects.filter(pk=self.lesson.pk).exists())

    def test_other_course_retrieve(self):
        response = self.client.get(f"{self.course_url}{self.other_course.pk}/")

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_other_course_update(self):
        response = self.client.patch(
            f"{self.course_url}{self.other_course.pk}/",
            {"title": "Попытка изменения"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_other_course_delete(self):
        response = self.client.delete(f"{self.course_url}{self.other_course.pk}/")

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_lesson_list(self):
        response = self.client.get(self.lesson_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["id"], self.lesson.pk)

    def test_lesson_retrieve(self):
        response = self.client.get(f"{self.lesson_url}{self.lesson.pk}/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["title"], self.lesson.title)

    def test_lesson_create(self):
        response = self.client.post(
            f"{self.lesson_url}create/",
            {
                "title": "Новый урок",
                "description": "Описание урока",
                "video_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "course": self.course.pk,
                "owner": self.other.pk,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        lesson = Lesson.objects.get(pk=response.data["id"])
        self.assertEqual(lesson.owner, self.user)

    def test_lesson_create_without_course(self):
        response = self.client.post(
            f"{self.lesson_url}create/",
            {
                "title": "Новый урок",
                "description": "Описание урока",
                "video_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_lesson_create_in_other_course(self):
        response = self.client.post(
            f"{self.lesson_url}create/",
            {
                "title": "Новый урок",
                "description": "Описание урока",
                "video_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "course": self.other_course.pk,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_lesson_update(self):
        response = self.client.put(
            f"{self.lesson_url}{self.lesson.pk}/update/",
            {
                "title": "Обновлённый урок",
                "description": "Новое описание",
                "video_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "course": self.course.pk,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.lesson.refresh_from_db()
        self.assertEqual(self.lesson.title, "Обновлённый урок")

    def test_lesson_partial_update(self):
        response = self.client.patch(
            f"{self.lesson_url}{self.lesson.pk}/update/",
            {"title": "Новое название"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_lesson_delete(self):
        response = self.client.delete(f"{self.lesson_url}{self.lesson.pk}/delete/")

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(Lesson.objects.filter(pk=self.lesson.pk).exists())

    def test_other_lesson_retrieve(self):
        response = self.client.get(f"{self.lesson_url}{self.other_lesson.pk}/")

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_other_lesson_update(self):
        response = self.client.patch(
            f"{self.lesson_url}{self.other_lesson.pk}/update/",
            {"title": "Попытка изменения"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_other_lesson_delete(self):
        response = self.client.delete(
            f"{self.lesson_url}{self.other_lesson.pk}/delete/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_moderator_course_list(self):
        self.client.force_authenticate(user=self.moderator)

        response = self.client.get(self.course_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 2)

    def test_moderator_course_retrieve(self):
        self.client.force_authenticate(user=self.moderator)

        response = self.client.get(f"{self.course_url}{self.course.pk}/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_moderator_course_update(self):
        self.client.force_authenticate(user=self.moderator)

        response = self.client.patch(
            f"{self.course_url}{self.course.pk}/",
            {"title": "Изменено модератором"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_moderator_course_create_forbidden(self):
        self.client.force_authenticate(user=self.moderator)

        response = self.client.post(
            self.course_url,
            {
                "title": "Курс модератора",
                "description": "Описание",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_moderator_course_delete_forbidden(self):
        self.client.force_authenticate(user=self.moderator)

        response = self.client.delete(f"{self.course_url}{self.course.pk}/")

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_moderator_lesson_list(self):
        self.client.force_authenticate(user=self.moderator)

        response = self.client.get(self.lesson_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 2)

    def test_moderator_lesson_retrieve(self):
        self.client.force_authenticate(user=self.moderator)

        response = self.client.get(f"{self.lesson_url}{self.lesson.pk}/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_moderator_lesson_update(self):
        self.client.force_authenticate(user=self.moderator)

        response = self.client.patch(
            f"{self.lesson_url}{self.lesson.pk}/update/",
            {"title": "Изменено модератором"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_moderator_lesson_create_forbidden(self):
        self.client.force_authenticate(user=self.moderator)

        response = self.client.post(
            f"{self.lesson_url}create/",
            {
                "title": "Урок модератора",
                "description": "Описание",
                "video_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "course": self.course.pk,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_moderator_lesson_delete_forbidden(self):
        self.client.force_authenticate(user=self.moderator)

        response = self.client.delete(f"{self.lesson_url}{self.lesson.pk}/delete/")

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )
