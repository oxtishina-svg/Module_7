from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand
from django.db import transaction

from lms.models import Course, Lesson
from users.models import User
from users.permissions import MODERATOR_GROUP


class Command(BaseCommand):
    help = "Создаёт демонстрационных пользователей для проверки JWT."

    @transaction.atomic
    def handle(self, *args, **options):
        group, _ = Group.objects.get_or_create(
            name=MODERATOR_GROUP,
        )

        users_data = [
            ("owner@example.com", "Owner"),
            ("other@example.com", "Other"),
            ("moderator@example.com", "Moderator"),
        ]

        created_users = {}

        for email, first_name in users_data:
            user, created = User.objects.get_or_create(
                email=email,
                defaults={"first_name": first_name},
            )

            if created:
                user.set_password("DemoPassword123!")
                user.save()

            created_users[email] = user

            self.stdout.write(f"Пользователь: {email}, ID: {user.pk}")

        owner = created_users["owner@example.com"]
        other = created_users["other@example.com"]
        moderator = created_users["moderator@example.com"]

        moderator.groups.add(group)

        for user, title in [
            (owner, "Курс первого пользователя"),
            (other, "Курс второго пользователя"),
        ]:
            course, _ = Course.objects.get_or_create(
                title=title,
                owner=user,
                defaults={
                    "description": "Демонстрационный курс.",
                },
            )

            lesson, _ = Lesson.objects.get_or_create(
                title="Демонстрационный урок",
                course=course,
                owner=user,
                defaults={
                    "description": "Урок для проверки прав.",
                    "video_url": "https://example.com/video",
                },
            )

            self.stdout.write(f"Владелец: {user.email}")

            self.stdout.write(f"ID курса: {course.pk}")

            self.stdout.write(f"ID урока: {lesson.pk}")

        self.stdout.write(self.style.SUCCESS("Демонстрационные данные готовы."))
