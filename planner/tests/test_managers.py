import pytest

from planner.models import Plan


@pytest.mark.parametrize(("status", "manager_method"), [
    (Plan.Status.ACTIVE, "active"),
    (Plan.Status.CANCELLED, "cancelled"),
    (Plan.Status.COMPLETED, "completed"),
])
def test_manager_filters_by_status(plans_by_status, status, manager_method):
    filtered = getattr(Plan.objects, manager_method)()

    assert list(filtered) == [plans_by_status[status]]


def test_manager_filters_by_event_date(plans_by_status):
    cancelled = plans_by_status[Plan.Status.CANCELLED]

    assert list(Plan.objects.for_date(cancelled.event.event_date)) == [
        cancelled,
    ]
