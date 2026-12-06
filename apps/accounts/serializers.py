"""DRF serializers for authentication, verification, and password management."""

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from apps.professions.models import Profession
from apps.professions.serializers import ProfessionSerializer

from .models import UserProfile
from .services import needs_profile_completion, normalize_email, normalize_interest_names

User = get_user_model()
MAX_PROFILE_PICTURE_BYTES = 5 * 1024 * 1024


class UserSerializer(serializers.ModelSerializer):
    """Public-safe representation of an authenticated user."""

    has_usable_password = serializers.SerializerMethodField()
    needs_profile_completion = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "is_email_verified",
            "has_usable_password",
            "needs_profile_completion",
            "date_joined",
        )
        read_only_fields = fields

    def get_has_usable_password(self, obj: User) -> bool:
        return obj.has_usable_password()

    def get_needs_profile_completion(self, obj: User) -> bool:
        return needs_profile_completion(obj)


class RegisterSerializer(serializers.Serializer):
    """Validate traditional registration fields and enforce uniqueness & password rules."""

    username = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, style={"input_type": "password"})
    confirm_password = serializers.CharField(
        write_only=True, style={"input_type": "password"}
    )
    profession_id = serializers.PrimaryKeyRelatedField(
        queryset=Profession.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )

    def validate_username(self, value: str) -> str:
        clean = value.strip()
        if not clean:
            raise serializers.ValidationError("Username is required.")
        User.username_validator(clean)
        if User.objects.filter(username__iexact=clean).exists():
            raise serializers.ValidationError("A user with that username already exists.")
        return clean

    def validate_email(self, value: str) -> str:
        clean = normalize_email(value)
        if User.objects.filter(email__iexact=clean).exists():
            raise serializers.ValidationError("A user with that email already exists.")
        return clean

    def validate(self, attrs: dict) -> dict:
        password = attrs.get("password", "")
        confirm_password = attrs.get("confirm_password", "")

        if password != confirm_password:
            raise serializers.ValidationError(
                {"confirm_password": ["Passwords do not match."]}
            )

        candidate_user = User(
            username=attrs.get("username", ""),
            email=attrs.get("email", ""),
        )
        try:
            validate_password(password, user=candidate_user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)})

        return attrs


class LoginSerializer(serializers.Serializer):
    """Accept username or email identifier alongside password."""

    identifier = serializers.CharField(required=False, allow_blank=False)
    username = serializers.CharField(required=False, allow_blank=False)
    email = serializers.CharField(required=False, allow_blank=False)
    password = serializers.CharField(write_only=True, style={"input_type": "password"})

    def validate(self, attrs: dict) -> dict:
        identifier = (
            attrs.get("identifier")
            or attrs.get("username")
            or attrs.get("email")
            or ""
        ).strip()
        if not identifier:
            raise serializers.ValidationError(
                {"identifier": ["Username or email is required."]}
            )
        attrs["identifier"] = identifier
        return attrs


class LogoutSerializer(serializers.Serializer):
    """Validate refresh token for JWT blacklisting on logout."""

    refresh = serializers.CharField()


class VerifyEmailSerializer(serializers.Serializer):
    """Validate uid + token payload for email verification."""

    uid = serializers.CharField()
    token = serializers.CharField()


class EmailActionSerializer(serializers.Serializer):
    """Single-email payload for verification resend and password reset requests."""

    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    """Validate reset token and matching new password fields."""

    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(
        write_only=True, style={"input_type": "password"}
    )
    confirm_password = serializers.CharField(
        write_only=True, style={"input_type": "password"}
    )

    def validate(self, attrs: dict) -> dict:
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError(
                {"confirm_password": ["Passwords do not match."]}
            )
        return attrs


class PasswordChangeSerializer(serializers.Serializer):
    """Validate current and new passwords for authenticated password change."""

    current_password = serializers.CharField(
        write_only=True, style={"input_type": "password"}
    )
    new_password = serializers.CharField(
        write_only=True, style={"input_type": "password"}
    )
    confirm_password = serializers.CharField(
        write_only=True, style={"input_type": "password"}
    )

    def validate(self, attrs: dict) -> dict:
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError(
                {"confirm_password": ["Passwords do not match."]}
            )
        return attrs


class ProfileSerializer(serializers.ModelSerializer):
    """Read-only user profile representation combining User, Profession, and Interests."""

    username = serializers.CharField(source="user.username", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    is_email_verified = serializers.BooleanField(
        source="user.is_email_verified", read_only=True
    )
    account_created_at = serializers.DateTimeField(
        source="user.date_joined", read_only=True
    )
    profession = ProfessionSerializer(read_only=True)
    interests = serializers.SerializerMethodField()
    needs_profile_completion = serializers.SerializerMethodField()

    class Meta:
        model = UserProfile
        fields = (
            "username",
            "email",
            "is_email_verified",
            "account_created_at",
            "full_name",
            "profile_picture",
            "profession",
            "interests",
            "needs_profile_completion",
            "updated_at",
        )
        read_only_fields = fields

    def get_interests(self, obj: UserProfile) -> list[str]:
        return [interest.name for interest in obj.interests.all()]

    def get_needs_profile_completion(self, obj: UserProfile) -> bool:
        return needs_profile_completion(obj.user)


class InterestsListField(serializers.Field):
    """Accept either a JSON list of strings or a comma-separated string."""

    def to_internal_value(self, data):
        if isinstance(data, list):
            return normalize_interest_names(data)
        if isinstance(data, str):
            return normalize_interest_names(data)
        raise serializers.ValidationError(
            "Interests must be a list of strings or a comma-separated string."
        )

    def to_representation(self, value):
        return list(value)


class ProfileUpdateSerializer(serializers.Serializer):
    """Validate partial profile updates (full name, profession, interests, avatar)."""

    full_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    profession_id = serializers.PrimaryKeyRelatedField(
        queryset=Profession.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )
    interests = InterestsListField(required=False)
    profile_picture = serializers.ImageField(required=False, allow_null=True)
    remove_profile_picture = serializers.BooleanField(required=False, default=False)

    def validate_profile_picture(self, image):
        if image is not None and image.size > MAX_PROFILE_PICTURE_BYTES:
            raise serializers.ValidationError(
                "Profile picture file size must be 5 MB or smaller."
            )
        return image
