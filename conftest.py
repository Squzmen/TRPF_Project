"""Изолированные данные для прикладных тестов Django."""

from datetime import timedelta

import pytest
from django.utils import timezone

from catalog.models import Event
from planner.models import Plan
from visitors.models import User as Visitor


@pytest.fixture
def account_factory(db, django_user_model):
    def create(username, password=None):
        visitor = Visitor.objects.create(
            name=username, age=25, preferred_category="концерт", budget=3000,
        )
        return django_user_model.objects.create_user(
            username=username, email=f"{username}@example.test",
            password=password, visitor=visitor, display_name=visitor.name,
        )

    return create


@pytest.fixture
def first_account(account_factory):
    return account_factory("anna")


@pytest.fixture
def second_account(account_factory):
    return account_factory("boris")


@pytest.fixture
def authenticated_client(client, first_account):
    client.force_login(first_account)
    return client


@pytest.fixture
def event_factory(db):
    def create(name, *, days=7, capacity=3):
        return Event.objects.create(
            name=name, category="концерт",
            event_date=timezone.localdate() + timedelta(days=days),
            age_limit=12, ticket_price=500, capacity=capacity,
        )

    return create


@pytest.fixture
def plan_factory(db):
    def create(owner, event, *, status=Plan.Status.ACTIVE, comment=""):
        return Plan.objects.create(
            owner=owner, user=owner.visitor, event=event,
            status=status, comment=comment,
        )

    return create


@pytest.fixture
def first_plan(plan_factory, first_account, event_factory):
    return plan_factory(first_account, event_factory("Первый концерт"))


@pytest.fixture
def second_plan(plan_factory, second_account, event_factory):
    return plan_factory(second_account, event_factory("Второй концерт"))


@pytest.fixture
def plans_by_status(plan_factory, first_account, event_factory):
    return {
        status: plan_factory(first_account, event_factory(name, days=days),
                             status=status)
        for status, name, days in (
            (Plan.Status.ACTIVE, "Активная запись", 7),
            (Plan.Status.CANCELLED, "Отменённая запись", 8),
            (Plan.Status.COMPLETED, "Посещённое мероприятие", -1),
        )
    }
