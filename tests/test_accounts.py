"""Проверка пользовательского пути и границ доступа ПР14."""

import re
from datetime import timedelta
from email import policy
from email.parser import BytesParser
from urllib.parse import urlsplit

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from catalog.models import Event
from planner.models import Plan

pytestmark = pytest.mark.django_db
PASSWORD = "Passphrase!7318"
NEW_PASSWORD = "AnotherPassphrase!3294"


def register_payload(**kwargs):
    return {
        "username": "music_fan", "display_name": "Меломан",
        "email": "music@example.test", "age": 25,
        "preferred_category": "Концерт", "budget": 4500,
        "password1": PASSWORD, "password2": PASSWORD, **kwargs,
    }


def test_register_login_profile_change_password_and_logout(client):
    users = get_user_model().objects
    assert client.post("/accounts/register/", register_payload(
        password2="different")).status_code == 200
    assert not users.exists()
    created = client.post("/accounts/register/", register_payload())
    assert created.url == "/accounts/registered/"
    account = users.get(username="music_fan")
    assert account.check_password(PASSWORD)
    assert account.visitor.preferred_category == "концерт"
    assert client.post("/accounts/register/", register_payload(
        email="other@example.test")).context["form"].has_error("username")
    assert client.post("/accounts/register/", register_payload(
        username="different")).context["form"].has_error("email")
    assert client.post("/accounts/login/", {
        "username": account.username, "password": "wrong",
    }).context["form"].non_field_errors()

    login = client.post("/accounts/login/?next=/plans/create/", {
        "username": account.username, "password": PASSWORD,
        "next": "/plans/create/",
    })
    assert login.url == "/plans/create/"
    response = client.post("/accounts/profile/", {
        "display_name": "Новое имя", "email": "new@example.test",
        "username": "forged_username",
    }, follow=True)
    assert "Новое имя" in response.content.decode()
    account.refresh_from_db()
    assert account.username == "music_fan"
    assert account.email == "new@example.test"
    assert account.visitor.name == "Новое имя"

    change = client.post("/accounts/password/change/", {
        "old_password": PASSWORD, "new_password1": NEW_PASSWORD,
        "new_password2": NEW_PASSWORD,
    })
    assert change.url == "/accounts/password/change/done/"
    assert "_auth_user_id" in client.session
    account.refresh_from_db()
    assert account.check_password(NEW_PASSWORD)
    assert client.get("/accounts/logout/").status_code == 405
    assert client.post("/accounts/logout/").url == "/"
    assert "_auth_user_id" not in client.session


def test_password_reset_writes_mail_and_invalidates_used_token(
        client, settings, tmp_path):
    settings.EMAIL_BACKEND = "django.core.mail.backends.filebased.EmailBackend"
    settings.EMAIL_FILE_PATH = tmp_path
    users = get_user_model().objects
    account = users.create_user("music_fan", "music@example.test", PASSWORD)
    unknown = client.post("/accounts/password/reset/", {
        "email": "unknown@example.test",
    })
    assert not list(tmp_path.iterdir())
    known = client.post("/accounts/password/reset/", {"email": account.email})
    assert unknown.url == known.url == "/accounts/password/reset/done/"
    filepath, = tmp_path.iterdir()
    message = BytesParser(policy=policy.default).parsebytes(
        filepath.read_bytes().split(b"\n---")[0],
    )
    body = message.get_payload(decode=True).decode()
    link = re.search(r"https?://\S+", body)
    reset_path = urlsplit(link.group()).path
    response = client.get(reset_path, follow=True)
    assert response.context["validlink"]
    confirm_path = response.redirect_chain[-1][0]
    done = client.post(confirm_path, {
        "new_password1": NEW_PASSWORD, "new_password2": NEW_PASSWORD,
    })
    assert done.url == "/accounts/password/reset/complete/"
    account.refresh_from_db()
    assert account.check_password(NEW_PASSWORD)
    assert not client.get(reset_path, follow=True).context["validlink"]


def test_owner_is_from_session_and_foreign_records_are_hidden(
        client, login_visitor):
    assert client.get("/plans/").url == "/accounts/login/?next=/plans/"
    assert client.get("/events/").status_code == 200
    assert client.get("/plans/statistics/").status_code == 200
    assert client.get("/accounts/profile/").status_code == 302

    first = login_visitor(2)
    event = Event.objects.create(
        name="Новый концерт", category="концерт",
        event_date=timezone.localdate() + timedelta(days=1),
        ticket_price=100, capacity=2,
    )
    other = get_user_model().objects.get(visitor_id=6)
    response = client.post("/plans/create/", {
        "event": event.pk, "user": other.visitor_id,
        "owner": other.pk, "comment": "Личная запись",
    })
    plan = Plan.objects.get(event=event)
    assert response.url == f"/plans/{plan.pk}/"
    assert plan.owner_id == first.pk and plan.user_id == first.visitor_id
    assert client.get(response.url).status_code == 200
    assert client.get(response.url + "edit/").status_code == 200

    login_visitor(6)
    assert client.get("/events/").status_code == 200
    assert client.get("/plans/statistics/").status_code == 200
    assert "Личная запись" not in client.get("/plans/").content.decode()
    response = client.get("/plans/", {"event": event.pk, "user": first.pk})
    assert response.context["total"] == 0
    for pk in (plan.pk, 99999):
        for suffix in ("", "edit/"):
            assert client.get(f"/plans/{pk}/{suffix}").status_code == 404
        assert client.post(f"/plans/{pk}/cancel/").status_code == 404
        edit = client.post(f"/plans/{pk}/edit/", {"event": event.pk})
        assert edit.status_code == 404
    plan.refresh_from_db()
    assert plan.status == Plan.Status.ACTIVE

    login_visitor(2)
    assert client.get(f"/plans/{plan.pk}/cancel/").status_code == 405
    assert client.post(f"/plans/{plan.pk}/cancel/").status_code == 302
    plan.refresh_from_db()
    assert plan.status == Plan.Status.CANCELLED


def test_csrf_requires_token_even_for_owner(login_visitor):
    first = login_visitor(1)
    strict = Client(SERVER_NAME="localhost", enforce_csrf_checks=True)
    strict.force_login(first)
    for url in ("/plans/create/", "/plans/1/edit/", "/plans/1/cancel/",
                "/accounts/logout/"):
        assert strict.post(url).status_code == 403
    assert Plan.objects.get(pk=1).status == Plan.Status.ACTIVE


def test_manager_role_and_cancel_permission(client, login_visitor):
    account = login_visitor(1)
    staff = get_user_model().objects.get(pk=account.pk)
    staff.is_staff = True
    staff.save(update_fields=["is_staff"])
    plan_url = reverse("admin:planner_plan_changelist")
    assert client.get(plan_url).status_code == 403
    group = Group.objects.get(name="Менеджеры записей")
    staff.groups.add(group)
    assert b"cancel_plans" in client.get(plan_url).content
    assert "Менеджер" in client.get("/").content.decode()
    assert client.get("/plans/2/").status_code == 404

    staff.groups.remove(group)
    for codename in ("view_plan", "change_plan"):
        staff.user_permissions.add(Permission.objects.get(
            content_type__app_label="planner", codename=codename,
        ))
    assert b"cancel_plans" not in client.get(plan_url).content
    cancel = Permission.objects.get(
        content_type__app_label="planner", codename="cancel_plan",
    )
    staff.user_permissions.add(cancel)
    assert b"cancel_plans" in client.get(plan_url).content
    staff.user_permissions.remove(cancel)
    assert b"cancel_plans" not in client.get(plan_url).content
    assert Plan.objects.get(pk=2).status == Plan.Status.ACTIVE
