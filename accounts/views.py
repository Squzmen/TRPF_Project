"""Регистрация и редактирование собственного профиля."""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView

from leisure.mixins import DataMixin

from .forms import ProfileForm, RegisterForm
from .models import User


class RegisterView(DataMixin, CreateView):
    model = User
    form_class = RegisterForm
    template_name = "accounts/form.html"
    title_page = "Регистрация"
    success_url = reverse_lazy("accounts:registered")
    extra_context = {"submit_label": "Зарегистрироваться"}


class ProfileView(LoginRequiredMixin, DataMixin, UpdateView):
    model = User
    form_class = ProfileForm
    template_name = "accounts/form.html"
    title_page = "Мой профиль"
    success_url = reverse_lazy("accounts:profile")
    extra_context = {"submit_label": "Сохранить", "show_profile": True}

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Профиль обновлён.")
        return response
