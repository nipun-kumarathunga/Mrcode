"""Django forms for the temporary Bootstrap 5 testing portal."""

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from apps.accounts.serializers import MAX_PROFILE_PICTURE_BYTES
from apps.accounts.services import normalize_email
from apps.professions.models import Profession

User = get_user_model()


class PortalRegisterForm(forms.Form):
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "johndoe"}),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(
            attrs={"class": "form-control", "placeholder": "you@example.com"}
        ),
    )
    profession = forms.ModelChoiceField(
        queryset=Profession.objects.filter(is_active=True).order_by(
            "display_order", "name"
        ),
        required=False,
        empty_label="Select now or complete after login (optional)",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )
    accept_terms = forms.BooleanField(
        label="I acknowledge the Mr.CODE Portal privacy and usage terms.",
        required=True,
        error_messages={"required": "Please acknowledge the terms to register."},
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )

    def clean_username(self) -> str:
        clean = self.cleaned_data["username"].strip()
        User.username_validator(clean)
        if User.objects.filter(username__iexact=clean).exists():
            raise ValidationError("A user with that username already exists.")
        return clean

    def clean_email(self) -> str:
        clean = normalize_email(self.cleaned_data["email"])
        if User.objects.filter(email__iexact=clean).exists():
            raise ValidationError("A user with that email already exists.")
        return clean

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get("password")
        confirm_password = cleaned.get("confirm_password")
        if password and confirm_password and password != confirm_password:
            self.add_error("confirm_password", "Passwords do not match.")
        if password:
            candidate = User(
                username=cleaned.get("username", ""),
                email=cleaned.get("email", ""),
            )
            try:
                validate_password(password, user=candidate)
            except ValidationError as exc:
                self.add_error("password", exc)
        return cleaned


class PortalLoginForm(forms.Form):
    identifier = forms.CharField(
        label="Username or Email",
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Username or email"}
        ),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )
    remember_me = forms.BooleanField(
        label="Remember me on this device",
        required=False,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )


class ResendVerificationForm(forms.Form):
    email = forms.EmailField(
        widget=forms.EmailInput(
            attrs={"class": "form-control", "placeholder": "you@example.com"}
        ),
    )


class PasswordResetRequestForm(forms.Form):
    email = forms.EmailField(
        widget=forms.EmailInput(
            attrs={"class": "form-control", "placeholder": "you@example.com"}
        ),
    )


class PortalPasswordResetConfirmForm(forms.Form):
    new_password = forms.CharField(
        label="New Password",
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )
    confirm_password = forms.CharField(
        label="Confirm New Password",
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get("new_password")
        p2 = cleaned.get("confirm_password")
        if p1 and p2 and p1 != p2:
            self.add_error("confirm_password", "Passwords do not match.")
        return cleaned


class ProfileCompletionForm(forms.Form):
    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Your full name"}
        ),
    )
    profession = forms.ModelChoiceField(
        queryset=Profession.objects.filter(is_active=True).order_by(
            "display_order", "name"
        ),
        empty_label="Select your profession",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    interests = forms.CharField(
        required=False,
        help_text="Comma-separated areas of interest (e.g., AI, Cybersecurity, Cloud).",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Artificial Intelligence, Cloud, Cybersecurity",
            }
        ),
    )


class ProfileUpdateForm(forms.Form):
    full_name = forms.CharField(
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    profession = forms.ModelChoiceField(
        queryset=Profession.objects.filter(is_active=True).order_by(
            "display_order", "name"
        ),
        required=False,
        empty_label="Select your profession",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    interests = forms.CharField(
        required=False,
        help_text="Comma-separated areas of interest.",
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    profile_picture = forms.ImageField(
        required=False,
        widget=forms.ClearableFileInput(attrs={"class": "form-control"}),
    )
    remove_profile_picture = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )

    def clean_profile_picture(self):
        image = self.cleaned_data.get("profile_picture")
        if image is not None and image.size > MAX_PROFILE_PICTURE_BYTES:
            raise ValidationError("Profile picture file size must be 5 MB or smaller.")
        return image


class PortalPasswordChangeForm(forms.Form):
    current_password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )
    new_password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get("new_password")
        p2 = cleaned.get("confirm_password")
        if p1 and p2 and p1 != p2:
            self.add_error("confirm_password", "Passwords do not match.")
        return cleaned
