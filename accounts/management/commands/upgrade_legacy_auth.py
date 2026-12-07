"""Подключение аккаунтов ПР14 к существующей SQLite-базе ПР13."""

from django.core.management import BaseCommand, CommandError, call_command
from django.db import DEFAULT_DB_ALIAS, connections, transaction
from django.db.migrations.recorder import MigrationRecorder


class Command(BaseCommand):
    help = "Подключает модель ПР14 к старой auth_user и применяет миграции."

    def add_arguments(self, parser):
        parser.add_argument("--database", default=DEFAULT_DB_ALIAS)

    def handle(self, *args, **options):
        alias = options["database"]
        connection = connections[alias]
        recorder = MigrationRecorder(connection)
        applied = recorder.applied_migrations()
        initial = ("accounts", "0001_initial")
        tables = set(connection.introspection.table_names())
        if initial not in applied and "auth_user" in tables:
            baseline = ("auth", "0012_alter_user_first_name_max_length")
            required = {
                "auth_user", "auth_user_groups", "auth_user_user_permissions",
            }
            if baseline not in applied or not required.issubset(tables):
                raise CommandError(
                    "База не соответствует схеме ПР13. Сначала примените "
                    "миграции в копии проекта на коммите ПР13.",
                )

            with connection.cursor() as cursor:
                columns = {
                    column.name for column in
                    connection.introspection.get_table_description(
                        cursor, "auth_user",
                    )
                }
            expected = {
                "id", "password", "last_login", "is_superuser", "username",
                "first_name", "last_name", "email", "is_staff", "is_active",
                "date_joined",
            }
            if columns != expected:
                raise CommandError("Столбцы auth_user отличаются от ПР13.")

            with transaction.atomic(using=alias):
                recorder.record_applied(*initial)
            self.stdout.write("Существующая auth_user подключена к accounts.")
        call_command("migrate", database=alias, interactive=False)
