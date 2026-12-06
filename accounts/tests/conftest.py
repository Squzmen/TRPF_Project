import pytest


@pytest.fixture
def raw_password():
    return "Rhapsody!Light-4837"


@pytest.fixture
def password_account(account_factory, raw_password):
    return account_factory("meloman", password=raw_password)


@pytest.fixture
def registration_data(raw_password):
    return {
        "username": "music_reader",
        "display_name": "Меломан",
        "email": "visitor@example.test",
        "age": 25,
        "preferred_category": "Концерт",
        "budget": 4500,
        "password1": raw_password,
        "password2": raw_password,
    }
