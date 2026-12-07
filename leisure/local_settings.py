"""Локальные настройки, зависящие от окружения."""

import os
from tempfile import NamedTemporaryFile

from django.core.management.utils import get_random_secret_key


def secret_key(path):
    configured_key = os.environ.get("DJANGO_SECRET_KEY")
    if configured_key:
        return configured_key
    if not path.exists():
        # Публикуем только полностью записанный файл, даже при двух запусках.
        with NamedTemporaryFile(dir=path.parent, delete=False) as pending:
            pending.write(get_random_secret_key().encode("ascii"))
        try:
            os.link(pending.name, path)
        except FileExistsError:
            pass
        finally:
            os.unlink(pending.name)
    return path.read_text(encoding="ascii")
