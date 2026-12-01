"""Общие настройки Django-представлений проекта."""


class DataMixin:
    """Общий контекст страницы и постраничный вывод списков."""

    title_page = ""
    extra_context = None
    paginate_by = 5

    def get_mixin_context(self, **context):
        return {"title": self.title_page, **context}

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(**context)

    def paginate_queryset(self, queryset, page_size):
        paginator = self.get_paginator(
            queryset, page_size, orphans=self.get_paginate_orphans(),
            allow_empty_first_page=self.get_allow_empty(),
        )
        # Сохраняем поведение предыдущего списка: неверный номер открывает
        # первую страницу, выход за диапазон – последнюю.
        number = self.kwargs.get(self.page_kwarg) or self.request.GET.get(
            self.page_kwarg,
        )
        page = paginator.page(paginator.num_pages) if number == "last" else (
            paginator.get_page(number)
        )
        return paginator, page, page.object_list, page.has_other_pages()
