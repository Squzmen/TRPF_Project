"""Связывание старых посетителей с учётными записями."""

from django.contrib.auth.hashers import make_password


def account_for_visitor(accounts, visitor):
    """Старые посетители получают учётную запись без права входа по паролю."""
    linked = accounts.filter(visitor_id=visitor.pk).first()
    if linked is not None:
        return linked

    base = f"legacy-visitor-{visitor.pk}"
    username = base
    suffix = 1
    while accounts.filter(username__iexact=username).exists():
        suffix += 1
        username = f"{base}-{suffix}"
    return accounts.create(
        username=username, display_name=visitor.name, visitor_id=visitor.pk,
        password=make_password(None),
    )
