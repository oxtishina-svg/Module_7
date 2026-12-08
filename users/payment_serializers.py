from rest_framework import serializers

from users.models import Payment


class CheckoutSerializer(serializers.Serializer):
    course_id = serializers.IntegerField(
        min_value=1,
        max_value=9223372036854775807,
    )


class StripePaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = (
            "id",
            "user",
            "course",
            "amount",
            "currency",
            "status",
            "payment_date",
            "payment_method",
            "stripe_product_id",
            "stripe_price_id",
            "stripe_session_id",
            "payment_url",
        )
        read_only_fields = fields
