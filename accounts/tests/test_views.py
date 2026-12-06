from django.contrib.auth import SESSION_KEY
from django.urls import reverse


def test_login_creates_session(client, password_account, raw_password):
    response = client.post(reverse("accounts:login"), {
        "username": password_account.username, "password": raw_password,
    })

    assert response.status_code == 302
    assert response.url == reverse("planner:list")
    assert client.session[SESSION_KEY] == str(password_account.pk)


def test_profile_can_change_only_own_public_fields(
        authenticated_client, first_account, second_account):
    username = first_account.username
    other_name = second_account.display_name
    other_email = second_account.email
    url = reverse("accounts:profile")

    response = authenticated_client.post(url, {
        "display_name": "Новое имя", "email": "updated@example.test",
        "username": "post-username", "id": second_account.pk,
    })

    assert response.status_code == 302
    assert response.url == url
    first_account.refresh_from_db()
    second_account.refresh_from_db()
    assert first_account.username == username
    assert first_account.display_name == "Новое имя"
    assert first_account.email == "updated@example.test"
    assert second_account.display_name == other_name
    assert second_account.email == other_email


def test_logout_ends_session(authenticated_client):
    response = authenticated_client.post(reverse("accounts:logout"))

    assert response.status_code == 302
    assert response.url == reverse("homepage:index")
    assert SESSION_KEY not in authenticated_client.session
    assert authenticated_client.get(reverse("planner:list")).status_code == 302
