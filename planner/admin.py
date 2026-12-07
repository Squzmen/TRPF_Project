"""Админ-панель приложения «Планы посетителей» (ПР10)."""

from django.contrib import admin

from planner.models import Plan


class PlanInlineBase(admin.TabularInline):
    """Записи внутри карточки мероприятия или посетителя."""

    model = Plan
    extra = 0
    show_change_link = True
    readonly_fields = ("created_at",)

    def get_readonly_fields(self, request, obj=None):
        if request.user.has_perm("planner.cancel_plan"):
            return self.readonly_fields
        return (*self.readonly_fields, "status")


class EventPlanInline(PlanInlineBase):
    """Записи на мероприятие: выбирается посетитель."""

    fields = ("user", "status", "comment", "created_at")
    autocomplete_fields = ("user",)


class UserPlanInline(PlanInlineBase):
    """Записи посетителя: выбирается мероприятие."""

    fields = ("event", "status", "comment", "created_at")
    autocomplete_fields = ("event",)


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    """Список записей: статус, связанные объекты, массовые действия."""

    list_display = (
        "id",
        "event",
        "event_date",
        "user",
        "owner",
        "status",
        "created_at",
    )
    list_display_links = ("id", "event")
    list_filter = ("status", "event__category", "event")
    search_fields = ("event__name", "user__name")
    ordering = ("event__event_date", "id")
    list_per_page = 20
    # Мероприятие и посетитель загружаются в том же SQL-запросе (JOIN).
    list_select_related = ("event", "user", "owner")
    autocomplete_fields = ("event", "user")
    readonly_fields = ("created_at", "owner")
    date_hierarchy = "event__event_date"
    actions = ("cancel_plans", "restore_plans", "complete_plans")

    def get_readonly_fields(self, request, obj=None):
        if self.has_cancel_permission(request):
            return self.readonly_fields
        return (*self.readonly_fields, "status")

    def save_model(self, request, obj, form, change):
        if not change or "user" in form.changed_data:
            obj.owner = getattr(obj.user, "account", None)
        super().save_model(request, obj, form, change)

    def has_cancel_permission(self, request):
        return (self.has_change_permission(request)
                and request.user.has_perm("planner.cancel_plan"))

    @admin.display(description="Дата мероприятия",
                   ordering="event__event_date")
    def event_date(self, obj):
        return obj.event.event_date

    def _set_status(self, request, queryset, status, message):
        updated = queryset.update(status=status)
        self.message_user(request, f"{message}: {updated}.")

    @admin.action(
        permissions=["cancel"], description="Отменить выбранные записи",
    )
    def cancel_plans(self, request, queryset):
        self._set_status(request, queryset, Plan.Status.CANCELLED,
                         "Отменено записей")

    @admin.action(description="Вернуть выбранные записи в активные")
    def restore_plans(self, request, queryset):
        self._set_status(request, queryset, Plan.Status.ACTIVE,
                         "Возвращено в активные")

    @admin.action(description="Отметить как посещённые")
    def complete_plans(self, request, queryset):
        self._set_status(request, queryset, Plan.Status.COMPLETED,
                         "Отмечено посещённых")
