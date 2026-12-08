from decimal import Decimal

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from lms.models import Course, Lesson, Subscription
from lms.validators import validate_material_links, validate_youtube_url
from users.permissions import is_moderator


class LessonSerializer(serializers.ModelSerializer):
    video_url = serializers.URLField(
        max_length=500,
        validators=[validate_youtube_url],
    )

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
        extra_kwargs = {
            "title": {
                "validators": [validate_material_links],
            },
            "description": {
                "validators": [validate_material_links],
            },
        }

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
    price = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("0.50"),
        required=False,
    )

    lessons_count = serializers.SerializerMethodField()
    lessons = serializers.SerializerMethodField()
    is_subscribed = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = (
            "id",
            "title",
            "preview",
            "description",
            "owner",
            "price",
            "lessons_count",
            "lessons",
            "is_subscribed",
        )
        read_only_fields = (
            "id",
            "owner",
            "lessons_count",
            "lessons",
            "is_subscribed",
        )
        extra_kwargs = {
            "title": {
                "validators": [validate_material_links],
            },
            "description": {
                "validators": [validate_material_links],
            },
        }

    def get_visible_lessons(self, obj):
        request = self.context.get("request")
        lessons = obj.lessons.all()

        if request is None:
            return lessons

        if is_moderator(request.user):
            return lessons

        return lessons.filter(owner=request.user)

    def get_lessons_count(self, obj) -> int:
        return self.get_visible_lessons(obj).count()

    @extend_schema_field(LessonSerializer(many=True))
    def get_lessons(self, obj):
        return LessonSerializer(
            self.get_visible_lessons(obj),
            many=True,
            context=self.context,
        ).data

    def get_is_subscribed(self, obj) -> bool:
        request = self.context.get("request")

        if request is None or not request.user.is_authenticated:
            return False

        return Subscription.objects.filter(
            user=request.user,
            course=obj,
        ).exists()


class SubscriptionSerializer(serializers.Serializer):
    course_id = serializers.IntegerField(
        min_value=1,
        max_value=9223372036854775807,
    )
