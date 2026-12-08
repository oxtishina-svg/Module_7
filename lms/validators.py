import re
from urllib.parse import urlsplit

from rest_framework.serializers import ValidationError


def validate_youtube_url(value):
    """Разрешает ссылки только на YouTube."""
    try:
        url = urlsplit(value)
        hostname = url.hostname or ""
    except ValueError:
        hostname = ""

    if not (hostname == "youtube.com" or hostname.endswith(".youtube.com")):
        raise ValidationError("Разрешены ссылки только на youtube.com.")


def validate_material_links(value):
    """Проверяет ссылки в текстовых материалах."""
    links = re.findall(
        r"(?:https?://|www\.)[^\s<>\"']+",
        value,
        flags=re.IGNORECASE,
    )

    for link in links:
        if link.lower().startswith("www."):
            link = f"https://{link}"

        validate_youtube_url(link)
