import pytest

from accounts.forms import RegisterForm

pytestmark = pytest.mark.django_db


def test_register_form_accepts_valid_data(registration_data):
    form = RegisterForm(registration_data)

    assert form.is_valid(), form.errors
    assert form.cleaned_data["preferred_category"] == "концерт"


def test_register_form_rejects_existing_username(first_account,
                                                 registration_data):
    form = RegisterForm({
        **registration_data, "username": first_account.username,
    })

    assert not form.is_valid()
    assert form.has_error("username", "unique")
