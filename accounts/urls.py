"""Маршруты учётных записей и встроенных представлений Django Auth."""

from django.contrib.auth import views as auth
from django.urls import path, reverse_lazy
from django.views.generic import TemplateView

from .forms import LoginForm
from .views import ProfileView, RegisterView

app_name = "accounts"


urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("registered/", TemplateView.as_view(
        template_name="accounts/status.html",
        extra_context={
            "title": "Регистрация завершена",
            "description": "Учётная запись создана. Теперь можно войти.",
            "continue_to_login": True,
        },
    ), name="registered"),
    path("login/", auth.LoginView.as_view(
        template_name="accounts/form.html", authentication_form=LoginForm,
        extra_context={
            "title": "Вход", "submit_label": "Войти", "show_login_help": True,
        },
    ), name="login"),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
    path("profile/", ProfileView.as_view(), name="profile"),
    path("password/change/", auth.PasswordChangeView.as_view(
        template_name="accounts/form.html",
        success_url=reverse_lazy("accounts:password_change_done"),
        extra_context={"submit_label": "Сменить пароль"},
    ), name="password_change"),
    path("password/change/done/", auth.PasswordChangeDoneView.as_view(
        template_name="accounts/status.html",
        extra_context={"description": "Новый пароль сохранён."},
    ), name="password_change_done"),
    path("password/reset/", auth.PasswordResetView.as_view(
        template_name="accounts/form.html",
        email_template_name="accounts/password_reset_email.txt",
        subject_template_name="accounts/password_reset_subject.txt",
        success_url=reverse_lazy("accounts:password_reset_done"),
        extra_context={"submit_label": "Получить ссылку"},
    ), name="password_reset"),
    path("password/reset/done/", auth.PasswordResetDoneView.as_view(
        template_name="accounts/status.html",
        extra_context={
            "description": "Если для адреса доступно восстановление, "
                           "мы отправили инструкцию.",
        },
    ), name="password_reset_done"),
    path("password/reset/<uidb64>/<token>/",
         auth.PasswordResetConfirmView.as_view(
             template_name="accounts/form.html",
             success_url=reverse_lazy("accounts:password_reset_complete"),
             extra_context={
                 "submit_label": "Сохранить новый пароль",
                 "show_reset_help": True,
             },
         ), name="password_reset_confirm"),
    path("password/reset/complete/", auth.PasswordResetCompleteView.as_view(
        template_name="accounts/status.html",
        extra_context={
            "description": "Войдите с новым паролем.",
            "continue_to_login": True,
        },
    ), name="password_reset_complete"),
]
