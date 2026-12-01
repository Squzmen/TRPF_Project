"""Главная страница и обработчик ошибки 404 (HTML формируют шаблоны)."""

from django.shortcuts import render
from django.views.generic import TemplateView

from leisure.mixins import DataMixin


class HomeView(DataMixin, TemplateView):
    """Главная страница проекта."""

    template_name = "homepage/index.html"
    title_page = "Главная"


def page_not_found(request, exception):
    """Собственная страница ошибки 404 для любого неизвестного адреса."""
    return render(
        request,
        "homepage/404.html",
        status=404,
    )
