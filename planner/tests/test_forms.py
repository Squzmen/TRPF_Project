import pytest
from django.core.exceptions import NON_FIELD_ERRORS

from planner.forms import OwnedPlanForm
from planner.models import Plan


def test_form_rejects_past_event(first_account, event_factory):
    event = event_factory("Прошедший концерт", days=-1)
    form = OwnedPlanForm({"event": event.pk}, visitor=first_account.visitor)

    assert not form.is_valid()
    assert form.has_error("event", "past_event")


def test_form_rejects_duplicate_active_plan(first_plan, first_account):
    form = OwnedPlanForm({"event": first_plan.event_id},
                         visitor=first_account.visitor)

    assert not form.is_valid()
    assert form.has_error(NON_FIELD_ERRORS, "duplicate")


def test_form_rejects_full_event(
        first_account, second_account, event_factory, plan_factory):
    event = event_factory("Концерт на одно место", capacity=1)
    plan_factory(first_account, event)
    form = OwnedPlanForm({"event": event.pk}, visitor=second_account.visitor)

    assert not form.is_valid()
    assert form.has_error(NON_FIELD_ERRORS, "rules")
    assert "свободных мест нет" in form.non_field_errors()[0]


@pytest.mark.parametrize("status", [
    Plan.Status.CANCELLED, Plan.Status.COMPLETED,
])
def test_inactive_plan_does_not_block_booking(
        first_account, event_factory, plan_factory, status):
    event = event_factory("Концерт на одно место", capacity=1)
    plan_factory(first_account, event, status=status)
    form = OwnedPlanForm({"event": event.pk}, visitor=first_account.visitor)

    assert form.is_valid(), form.errors
    assert form.cleaned_data["event"] == event


def test_form_can_keep_its_current_event(
        first_account, event_factory, plan_factory):
    event = event_factory("Концерт на одно место", capacity=1)
    plan = plan_factory(first_account, event)
    form = OwnedPlanForm({"event": event.pk}, visitor=first_account.visitor,
                         instance=plan)

    assert form.is_valid(), form.errors


@pytest.mark.parametrize(("length", "valid"), [(500, True), (501, False)])
def test_owned_form_checks_comment_length_on_server(first_plan, length, valid):
    form = OwnedPlanForm(
        {"event": first_plan.event_id, "comment": "а" * length},
        visitor=first_plan.user, instance=first_plan,
    )

    assert form.is_valid() is valid
    if not valid:
        assert form.has_error("comment", "max_length")
