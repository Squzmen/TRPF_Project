def test_user_persists_password_hash(password_account, raw_password):
    password_account.refresh_from_db()

    assert password_account.username == "meloman"
    assert password_account.visitor.name == "meloman"
    assert password_account.password != raw_password
    assert password_account.check_password(raw_password)
    assert not password_account.check_password("incorrect")
