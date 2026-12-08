from rest_framework import serializers

from lms.models import Course, Lesson
from users.permissions import is_moderator


class LessonSerializer(serializers.ModelSerializer):

    class Meta:
        model = Lesson
        fields = (
            "id",
            "title",
            "description",
            "preview",
            "video_url",
            "course",
            "owner",
        )
        read_only_fields = ("id", "owner")

    def validate_course(self, course):
        request = self.context.get("request")

        if request is None:
            return course

        if is_moderator(request.user):
            return course

        if course.owner_id != request.user.pk:
            raise serializers.ValidationError(
                "Вы можете добавлять уроки только в свои курсы."
            )

        return course


class CourseSerializer(serializers.ModelSerializer):
    lessons_count = serializers.SerializerMethodField()
    lessons = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = (
            "id",
            "title",
            "preview",
            "description",
            "owner",
            "lessons_count",
            "lessons",
        )
        read_only_fields = (
            "id",
            "owner",
            "lessons_count",
            "lessons",
        )

    def get_visible_lessons(self, obj):
        request = self.context.get("request")
        lessons = obj.lessons.all()

        if request is None:
            return lessons

        if is_moderator(request.user):
            return lessons

        return lessons.filter(owner=request.user)

    def get_lessons_count(self, obj):
        return self.get_visible_lessons(obj).count()

    def get_lessons(self, obj):
        lessons = self.get_visible_lessons(obj)

        return LessonSerializer(
            lessons,
            many=True,
            context=self.context,
        ).data
