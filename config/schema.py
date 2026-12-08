from drf_spectacular.openapi import AutoSchema


class ProjectAutoSchema(AutoSchema):
    """Добавляет описания стандартных ошибок API."""

    def get_operation(self, *args, **kwargs):
        operation = super().get_operation(*args, **kwargs)

        if operation is None:
            return None

        responses = operation.setdefault("responses", {})

        if self.method in ("POST", "PUT", "PATCH"):
            responses.setdefault(
                "400",
                {"description": "Ошибка валидации данных"},
            )

        if any(operation.get("security", [])):
            responses.setdefault(
                "401",
                {"description": "Требуется авторизация"},
            )

        if "{" in self.path:
            responses.setdefault(
                "404",
                {"description": "Объект не найден"},
            )

        if self.method in ("POST", "PUT", "PATCH", "DELETE"):
            if any(operation.get("security", [])):
                responses.setdefault(
                    "403",
                    {"description": "Недостаточно прав"},
                )

        if self.method == "DELETE" and (
            "/courses/" in self.path or "/lessons/" in self.path
        ):
            responses.setdefault(
                "409",
                {"description": "Удаление связанного объекта запрещено"},
            )

        return operation
