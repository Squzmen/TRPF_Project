import pytest
from django.urls import reverse


@pytest.mark.parametrize("signed_in", [False, True], ids=["guest", "owner"])
def test_statistics_counts_all_statuses(
        client, first_account, plans_by_status, signed_in):
    if signed_in:
        client.force_login(first_account)

    response = client.get(reverse("planner:statistics"))

    assert response.status_code == 200
    assert response.context["by_status"] == {
        "total": len(plans_by_status), "active": 1,
        "cancelled": 1, "completed": 1,
    }
