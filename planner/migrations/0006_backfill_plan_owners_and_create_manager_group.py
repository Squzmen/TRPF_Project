"""Привязка записей ПР13 к аккаунтам и создание роли менеджера."""

from django.db import migrations

from accounts.legacy import account_for_visitor


def backfill_plan_owners_and_create_manager_group(apps, schema_editor):
    alias = schema_editor.connection.alias
    accounts = apps.get_model("accounts", "User").objects.using(alias)
    visitors = apps.get_model("visitors", "User").objects.using(alias)
    plans = apps.get_model("planner", "Plan").objects.using(alias)
    for visitor in visitors.iterator():
        account = account_for_visitor(accounts, visitor)
        plans.filter(user_id=visitor.pk, owner__isnull=True).update(
            owner_id=account.pk,
        )

    content_types = apps.get_model("contenttypes", "ContentType").objects
    existing = content_types.using(alias).filter(model="user")
    # Старые права на стандартных пользователей сохраняют свои PK и связи.
    if not existing.filter(app_label="accounts").exists():
        existing.filter(app_label="auth").update(app_label="accounts")

    content_type, _ = content_types.using(alias).get_or_create(
        app_label="planner", model="plan",
    )
    permissions = apps.get_model("auth", "Permission").objects.using(alias)
    groups = apps.get_model("auth", "Group").objects.using(alias)
    group, _ = groups.get_or_create(name="Менеджеры записей")
    for codename, name in (
        ("view_plan", "Can view Запись"),
        ("change_plan", "Can change Запись"),
        ("cancel_plan", "Может отменять любые записи"),
    ):
        permission, _ = permissions.get_or_create(
            content_type_id=content_type.pk, codename=codename,
            defaults={"name": name},
        )
        group.permissions.add(permission)


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0002_user_display_name_user_visitor"),
        ("planner", "0005_alter_plan_options_plan_owner"),
    ]
    operations = [
        migrations.RunPython(
            backfill_plan_owners_and_create_manager_group,
            migrations.RunPython.noop,
        ),
    ]
