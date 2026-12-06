"""REST API views for authentication, email verification, and password management."""

from django.conf import settings
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError

from .permissions import IsVerifiedUser
from .serializers import (
    EmailActionSerializer,
    LoginSerializer,
    LogoutSerializer,
    PasswordChangeSerializer,
    PasswordResetConfirmSerializer,
    ProfileSerializer,
    ProfileUpdateSerializer,
    RegisterSerializer,
    UserSerializer,
    VerifyEmailSerializer,
)
from .services import (
    _UNSET,
    authenticate_credentials,
    blacklist_refresh_token,
    change_user_password,
    confirm_password_reset,
    get_or_create_user_profile,
    issue_jwt_for_user,
    register_user,
    resend_verification_email,
    send_password_reset_email,
    update_user_profile,
    verify_email_token,
)
from .throttles import (
    LoginRateThrottle,
    PasswordResetThrottle,
    RegisterRateThrottle,
    VerificationResendThrottle,
)


class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [RegisterRateThrottle]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = register_user(
            username=serializer.validated_data["username"],
            email=serializer.validated_data["email"],
            password=serializer.validated_data["password"],
            profession=serializer.validated_data.get("profession_id"),
            request=request,
        )
        return Response(
            {
                "detail": "Registration successful. Please check your email to verify your account.",
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [LoginRateThrottle]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user, error_message, error_code = authenticate_credentials(
            identifier=serializer.validated_data["identifier"],
            password=serializer.validated_data["password"],
            request=request,
        )
        if error_code == "invalid_credentials":
            return Response(
                {"detail": error_message, "code": error_code},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        if error_code == "email_not_verified":
            return Response(
                {"detail": error_message, "code": error_code, "email": user.email},
                status=status.HTTP_403_FORBIDDEN,
            )

        tokens = issue_jwt_for_user(user)
        return Response(
            {
                **tokens,
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            blacklist_refresh_token(serializer.validated_data["refresh"])
        except TokenError:
            return Response(
                {"detail": "Invalid or expired refresh token."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {"detail": "Logged out successfully."}, status=status.HTTP_200_OK
        )


class MeView(APIView):
    permission_classes = [IsVerifiedUser]

    def get(self, request):
        return Response(UserSerializer(request.user).data, status=status.HTTP_200_OK)


class VerifyEmailView(APIView):
    permission_classes = [AllowAny]

    def _verify(self, data):
        serializer = VerifyEmailSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        success, message, user = verify_email_token(
            uidb64=serializer.validated_data["uid"],
            token=serializer.validated_data["token"],
        )
        if not success:
            return Response(
                {"detail": message, "verified": False},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {
                "detail": message,
                "verified": True,
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )

    def get(self, request):
        return self._verify(request.query_params)

    def post(self, request):
        return self._verify(request.data)


class ResendVerificationEmailView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [VerificationResendThrottle]

    def post(self, request):
        serializer = EmailActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        message = resend_verification_email(
            email=serializer.validated_data["email"],
            request=request,
        )
        return Response({"detail": message}, status=status.HTTP_200_OK)


class PasswordResetRequestView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [PasswordResetThrottle]

    def post(self, request):
        serializer = EmailActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        message = send_password_reset_email(
            email=serializer.validated_data["email"],
            request=request,
        )
        return Response({"detail": message}, status=status.HTTP_200_OK)


class PasswordResetConfirmView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            success, message = confirm_password_reset(
                uidb64=serializer.validated_data["uid"],
                token=serializer.validated_data["token"],
                new_password=serializer.validated_data["new_password"],
            )
        except DjangoValidationError as exc:
            return Response(
                {"new_password": list(exc.messages)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not success:
            return Response({"detail": message}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"detail": message}, status=status.HTTP_200_OK)


class PasswordChangeView(APIView):
    permission_classes = [IsVerifiedUser]

    def post(self, request):
        serializer = PasswordChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            change_user_password(
                user=request.user,
                current_password=serializer.validated_data["current_password"],
                new_password=serializer.validated_data["new_password"],
            )
        except DjangoValidationError as exc:
            return Response(
                {"detail": exc.messages if len(exc.messages) > 1 else exc.messages[0]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {"detail": "Password changed successfully."}, status=status.HTTP_200_OK
        )


class GoogleOAuthConfigView(APIView):
    """Expose safe Google OAuth availability metadata without leaking credentials."""

    permission_classes = [AllowAny]

    def get(self, request):
        configured = bool(
            getattr(settings, "GOOGLE_CLIENT_ID", "")
            and getattr(settings, "GOOGLE_CLIENT_SECRET", "")
        )
        return Response(
            {
                "configured": configured,
                "login_url": "/accounts/google/login/",
            },
            status=status.HTTP_200_OK,
        )


class ProfileView(APIView):
    """Retrieve or partially update the authenticated verified user's profile."""

    permission_classes = [IsVerifiedUser]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request):
        profile = get_or_create_user_profile(request.user)
        return Response(
            ProfileSerializer(profile, context={"request": request}).data,
            status=status.HTTP_200_OK,
        )

    def patch(self, request):
        serializer = ProfileUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        profile = update_user_profile(
            request.user,
            full_name=data.get("full_name", _UNSET),
            profession=data.get("profession_id", _UNSET),
            interests=data.get("interests", _UNSET),
            profile_picture=data.get("profile_picture", _UNSET),
            remove_profile_picture=data.get("remove_profile_picture", False),
        )
        return Response(
            ProfileSerializer(profile, context={"request": request}).data,
            status=status.HTTP_200_OK,
        )
