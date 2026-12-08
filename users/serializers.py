from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from rest_framework import serializers

from lms.serializers import CourseSerializer, LessonSerializer
from users.models import Payment, User
from users.permissions import is_moderator


class PaymentSerializer(serializers.ModelSerializer):

    class Meta:
        model = Payment
        fields = (
            "id",
            "user",
            "payment_date",
            "course",
            "lesson",
            "amount",
            "payment_method",
            "currency",
            "status",
        )


class PaymentDetailSerializer(PaymentSerializer):
    course = serializers.SerializerMethodField()
    lesson = serializers.SerializerMethodField()

    def get_course(self, obj) -> dict | None:
        if obj.course is None:
            return None

        request = self.context.get("request")

        if request is not None:
            user = request.user

            if not (is_moderator(user) or obj.course.owner_id == user.pk):
                return {"id": obj.course_id}

        return CourseSerializer(
            obj.course,
            context=self.context,
        ).data

    def get_lesson(self, obj) -> dict | None:
        if obj.lesson is None:
            return None

        request = self.context.get("request")

        if request is not None:
            user = request.user

            if not (is_moderator(user) or obj.lesson.owner_id == user.pk):
                return {"id": obj.lesson_id}

        return LessonSerializer(
            obj.lesson,
            context=self.context,
        ).data


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        required=True,
        trim_whitespace=False,
    )

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "password",
            "first_name",
            "last_name",
            "phone",
            "city",
            "avatar",
        )
        read_only_fields = ("id",)

    def validate_email(self, value):
        value = User.objects.normalize_email(value).lower()

        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                "Пользователь с таким email уже существует."
            )

        return value

    def validate(self, attrs):
        user = User(
            email=attrs.get("email"),
            first_name=attrs.get("first_name", ""),
            last_name=attrs.get("last_name", ""),
        )

        try:
            validate_password(attrs["password"], user=user)

        except ValidationError as error:
            raise serializers.ValidationError({"password": error.messages})

        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class PublicUserSerializer(serializers.ModelSerializer):

    class Meta:
        model = User
        fields = (
            "id",
            "first_name",
            "city",
            "avatar",
        )
        read_only_fields = fields


class UserSerializer(serializers.ModelSerializer):
    payments = PaymentDetailSerializer(
        many=True,
        read_only=True,
    )

    password = serializers.CharField(
        write_only=True,
        required=False,
        trim_whitespace=False,
    )

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "first_name",
            "last_name",
            "phone",
            "city",
            "avatar",
            "password",
            "payments",
        )
        read_only_fields = ("id", "payments")

    def validate_email(self, value):
        value = User.objects.normalize_email(value).lower()

        queryset = User.objects.filter(email__iexact=value)

        if self.instance is not None:
            queryset = queryset.exclude(pk=self.instance.pk)

        if queryset.exists():
            raise serializers.ValidationError(
                "Пользователь с таким email уже существует."
            )

        return value

    def validate_password(self, value):
        try:
            validate_password(value, user=self.instance)

        except ValidationError as error:
            raise serializers.ValidationError(error.messages)

        return value

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)

        instance = super().update(instance, validated_data)

        if password is not None:
            instance.set_password(password)
            instance.save(update_fields=["password"])

        return instance
