from decimal import Decimal

from catalog.models import Event
from planner.models import Plan


def test_event_persists_with_related_plan(first_plan, first_account):
    stored = Event.objects.get(pk=first_plan.event_id)
    plan = Plan.objects.get(pk=first_plan.pk)

    assert stored.name == "Первый концерт"
    assert stored.category == "концерт"
    assert stored.ticket_price == Decimal("500")
    assert stored.capacity == 3
    assert str(stored) == stored.name
    assert plan.event_id == stored.pk
    assert plan.owner_id == first_account.pk
    assert plan.user_id == first_account.visitor_id
    assert list(stored.plans.all()) == [plan]
