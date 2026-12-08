import requests
from django.conf import settings


class StripeServiceError(Exception):
    """Ошибка взаимодействия со Stripe."""


def stripe_request(method, endpoint, data=None):
    """Выполняет запрос к Stripe API."""

    key = settings.STRIPE_SECRET_KEY

    if not key.startswith(("sk_test_", "rk_test_")):
        raise StripeServiceError("Не настроен тестовый ключ Stripe.")

    try:
        response = requests.request(
            method=method,
            url=f"https://api.stripe.com/v1/{endpoint}",
            auth=(key, ""),
            data=data,
            timeout=15,
        )
        response.raise_for_status()
        result = response.json()

    except (requests.RequestException, ValueError) as error:
        raise StripeServiceError("Не удалось выполнить запрос к Stripe.") from error

    if not isinstance(result, dict):
        raise StripeServiceError("Некорректный ответ Stripe.")

    return result


def create_stripe_product(course):
    """Создаёт продукт Stripe."""

    return stripe_request(
        "POST",
        "products",
        {"name": course.title},
    )


def create_stripe_price(product_id, amount):
    """Создаёт цену в минимальных единицах валюты."""

    return stripe_request(
        "POST",
        "prices",
        {
            "product": product_id,
            "unit_amount": int(amount * 100),
            "currency": "usd",
        },
    )


def create_stripe_session(price_id):
    """Создаёт платёжную сессию."""

    return stripe_request(
        "POST",
        "checkout/sessions",
        {
            "mode": "payment",
            "line_items[0][price]": price_id,
            "line_items[0][quantity]": 1,
            "success_url": settings.STRIPE_SUCCESS_URL,
            "cancel_url": settings.STRIPE_CANCEL_URL,
        },
    )


def retrieve_stripe_session(session_id):
    """Получает информацию о платёжной сессии."""

    return stripe_request(
        "GET",
        f"checkout/sessions/{session_id}",
    )
