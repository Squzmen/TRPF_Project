"""Формы регистрации, входа и обновления профиля."""

from django import forms
from django.contrib.auth.forms import (
    AuthenticationForm, UserCreationForm, UsernameField,
)
from django.core.exceptions import ValidationError
from django.db import transaction

from homepage.forms import BootstrapFormMixin
from visitors.models import User as Visitor

from .models import User


class UniqueEmailMixin:
    def clean_email(self):
        email = self.cleaned_data["email"]
        if User.objects.filter(email__iexact=email).exclude(
            pk=self.instance.pk,
        ).exists():
            raise ValidationError("Этот адрес уже используется.")
        return email


class RegisterForm(BootstrapFormMixin, UniqueEmailMixin, UserCreationForm):
    display_name = forms.CharField(label="Имя для отображения", max_length=100)
    email = forms.EmailField(label="Электронная почта")
    age = forms.IntegerField(label="Возраст", min_value=0, max_value=150)
    preferred_category = forms.CharField(
        label="Любимая категория", max_length=50,
    )
    budget = forms.DecimalField(
        label="Бюджет на билет, руб.", min_value=0,
        max_digits=10, decimal_places=2,
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = (
            "username", "display_name", "email", "age",
            "preferred_category", "budget",
        )

    def clean_preferred_category(self):
        return self.cleaned_data["preferred_category"].lower()

    @transaction.atomic
    def save(self, commit=True):
        account = super().save(commit=False)
        if commit:
            data = self.cleaned_data
            account.visitor = Visitor.objects.create(
                name=data["display_name"], age=data["age"],
                preferred_category=data["preferred_category"],
                budget=data["budget"],
            )
            account.save()
        return account


class LoginForm(BootstrapFormMixin, AuthenticationForm):
    """Стандартная проверка Django с оформлением проекта."""

    username = UsernameField(
        label="Логин", widget=forms.TextInput(attrs={"autofocus": True}),
    )


class ProfileForm(BootstrapFormMixin, UniqueEmailMixin, forms.ModelForm):
    display_name = forms.CharField(label="Имя для отображения", max_length=100)
    email = forms.EmailField(label="Электронная почта")

    class Meta:
        model = User
        fields = ("display_name", "email")

    @transaction.atomic
    def save(self, commit=True):
        account = super().save(commit=commit)
        if commit and account.visitor_id:
            Visitor.objects.filter(pk=account.visitor_id).update(
                name=account.display_name,
            )
        return account
