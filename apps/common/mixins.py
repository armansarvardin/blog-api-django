from typing import Any

from rest_framework.serializers import BaseSerializer


class ValidationMixin:
    def get_valid_serializer(self, serializer_class: type[BaseSerializer], **kwargs: Any) -> BaseSerializer:
        serializer = serializer_class(**kwargs)
        serializer.is_valid(raise_exception=True)
        return serializer
