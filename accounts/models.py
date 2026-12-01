"""Учётная запись Django и связь с посетителем предметной области."""

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    display_name = models.CharField(
        "Имя для отображения", max_length=100, blank=True,
    )
    visitor = models.OneToOneField(
        "visitors.User", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="account", verbose_name="Посетитель",
    )

    class Meta(AbstractUser.Meta):
        # Сохраняет таблицу, идентификаторы и связи стандартных пользователей.
        db_table = "auth_user"

    def get_display_name(self):
        return self.display_name or self.get_username()
