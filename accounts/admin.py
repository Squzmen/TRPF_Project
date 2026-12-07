"""Администрирование учётных записей, групп и разрешений."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from planner.models import Plan

from .models import User


class OwnedPlanInline(admin.TabularInline):
    model = Plan
    fk_name = "owner"
    fields = ("event", "status", "created_at")
    readonly_fields = fields
    extra = 0
    can_delete = False
    show_change_link = True

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = (*UserAdmin.list_display, "display_name", "visitor")
    list_select_related = ("visitor",)
    search_fields = (*UserAdmin.search_fields, "display_name")
    autocomplete_fields = ("visitor",)
    fieldsets = (*UserAdmin.fieldsets, (
        "Культурный досуг", {"fields": ("display_name", "visitor")},
    ))
    add_fieldsets = (*UserAdmin.add_fieldsets, (
        "Культурный досуг",
        {"fields": ("email", "display_name", "visitor")},
    ))
    inlines = (OwnedPlanInline,)
