import pytest
from django.urls import reverse

from planner.models import Plan


def test_authenticated_list_shows_only_own_plans(
        authenticated_client, first_account, first_plan, second_plan,
        plan_factory):
    another = plan_factory(first_account, second_plan.event)

    response = authenticated_client.get(reverse("planner:list"))

    assert response.status_code == 200
    assert {row["id"] for row in response.context["plans"]} == {
        first_plan.pk, another.pk,
    }
    assert response.context["total"] == 2


def test_other_account_sees_its_plan(client, second_account, second_plan):
    client.force_login(second_account)

    response = client.get(reverse("planner:list"))

    assert response.status_code == 200
    assert [row["id"] for row in response.context["plans"]] == [second_plan.pk]


def test_detail_shows_context_and_related_event(
        authenticated_client, first_plan):
    url = reverse("planner:detail", args=[first_plan.pk])

    response = authenticated_client.get(url)

    assert response.status_code == 200
    assert response.context["plan"] == first_plan
    assert response.context["plan"].event.name == first_plan.event.name
    assert first_plan.event.name in response.content.decode()


def test_detail_returns_404_for_missing_plan(authenticated_client):
    response = authenticated_client.get(reverse("planner:detail", args=[9999]))

    assert response.status_code == 404


@pytest.mark.parametrize("name", ["list", "detail"])
def test_guest_redirects_to_login(client, first_plan, name):
    args = [first_plan.pk] if name == "detail" else []
    url = reverse(f"planner:{name}", args=args)

    response = client.get(url)

    assert response.status_code == 302
    assert response.url == f"{reverse('accounts:login')}?next={url}"


def test_detail_checks_ownership(
        authenticated_client, first_plan, second_plan):
    own = reverse("planner:detail", args=[first_plan.pk])
    foreign = reverse("planner:detail", args=[second_plan.pk])

    assert authenticated_client.get(own).status_code == 200
    assert authenticated_client.get(foreign).status_code == 404


@pytest.mark.parametrize("operation", ["update", "cancel"])
def test_foreign_plan_cannot_be_changed(
        authenticated_client, first_plan, second_plan, operation):
    url = reverse(f"planner:{operation}", args=[second_plan.pk])
    original = (second_plan.event_id, second_plan.owner_id,
                second_plan.user_id, second_plan.status, second_plan.comment)
    count = Plan.objects.count()

    response = authenticated_client.post(url, {
        "event": first_plan.event_id, "comment": "Попытка замены",
    })

    assert response.status_code == 404
    second_plan.refresh_from_db()
    assert (second_plan.event_id, second_plan.owner_id, second_plan.user_id,
            second_plan.status, second_plan.comment) == original
    assert Plan.objects.count() == count


@pytest.mark.parametrize(("method", "http_status", "status"), [
    ("get", 405, Plan.Status.ACTIVE),
    ("post", 302, Plan.Status.CANCELLED),
])
def test_cancel_accepts_only_post(authenticated_client, first_plan,
                                  method, http_status, status):
    url = reverse("planner:cancel", args=[first_plan.pk])

    response = getattr(authenticated_client, method)(url)

    assert response.status_code == http_status
    first_plan.refresh_from_db()
    assert first_plan.status == status


@pytest.mark.parametrize("status", [
    Plan.Status.CANCELLED, Plan.Status.COMPLETED,
])
def test_cannot_cancel_inactive_plan(authenticated_client, plans_by_status,
                                     status):
    plan = plans_by_status[status]
    url = reverse("planner:cancel", args=[plan.pk])

    response = authenticated_client.post(url)

    assert response.status_code == 404
    plan.refresh_from_db()
    assert plan.status == status


def test_update_changes_event_but_keeps_owner_and_row(
        authenticated_client, first_plan, second_plan):
    url = reverse("planner:update", args=[first_plan.pk])
    original_owner = first_plan.owner_id
    original_visitor = first_plan.user_id
    count = Plan.objects.count()

    response = authenticated_client.post(url, {
        "event": second_plan.event_id, "comment": "Новое мероприятие",
        "owner": second_plan.owner_id, "user": second_plan.user_id,
    })

    assert response.status_code == 302
    assert response.url == reverse("planner:detail", args=[first_plan.pk])
    first_plan.refresh_from_db()
    assert first_plan.event_id == second_plan.event_id
    assert first_plan.comment == "Новое мероприятие"
    assert first_plan.owner_id == original_owner
    assert first_plan.user_id == original_visitor
    assert Plan.objects.count() == count
