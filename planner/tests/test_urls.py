import pytest
from django.urls import resolve, reverse

from planner.views import PlanDetailView, PlanListView, PlanUpdateView


@pytest.mark.parametrize(("name", "kwargs", "path", "view"), [
    ("list", {}, "/plans/", PlanListView),
    ("detail", {"plan_id": 7}, "/plans/7/", PlanDetailView),
    ("update", {"plan_id": 7}, "/plans/7/edit/", PlanUpdateView),
])
def test_named_plan_routes(name, kwargs, path, view):
    actual_path = reverse(f"planner:{name}", kwargs=kwargs)

    assert actual_path == path
    match = resolve(actual_path)
    assert match.func.view_class is view
    assert match.kwargs == kwargs
