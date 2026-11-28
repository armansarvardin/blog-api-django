from typing import Any

from django.contrib.auth import password_validation
from rest_framework import serializers

from apps.auths.models import BlogUser

EMAIL_TAKEN_MESSAGE = 'A user with this email already exists.'
INVALID_CREDENTIALS_MESSAGE = 'Invalid email or password.'


class RegisterSerializer(serializers.ModelSerializer):
    class Meta:
        model = BlogUser
        fields = ('id', 'email', 'first_name', 'last_name', 'password')
        extra_kwargs = {'password': {'write_only': True}}

    def validate_email(self, value: str) -> str:
        email = value.lower()
        if BlogUser.objects.filter(email=email).exists():
            raise serializers.ValidationError(EMAIL_TAKEN_MESSAGE)
        return email

    def validate_password(self, value: str) -> str:
        password_validation.validate_password(value)
        return value

    def create(self, validated_data: dict[str, Any]) -> BlogUser:
        return BlogUser.objects.create_user(**validated_data)


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        user = BlogUser.objects.filter(email=attrs['email'].lower()).first()
        if user is None or not user.is_active or not user.check_password(attrs['password']):
            raise serializers.ValidationError(INVALID_CREDENTIALS_MESSAGE)
        attrs['user'] = user
        return attrs


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = BlogUser
        fields = ('id', 'email', 'first_name', 'last_name')
        read_only_fields = ('id', 'email')
