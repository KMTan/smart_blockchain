from account.account import Account


def test_sign_and_verify():
    account = Account()
    data = {"id": "foo", "value": 1000}
    signature = account.sign(data)
    assert Account.verify(account.public_key, data, signature) is True


def test_verify_modified_data():
    account = Account()
    data = {"id": "foo", "value": 1000}
    signature = account.sign(data)
    data["value"] = 2000
    assert Account.verify(account.public_key, data, signature) is False


def test_verify_with_different_public_key():
    account1 = Account()
    account2 = Account()
    data = {"id": "foo", "value": 1000}
    signature = account1.sign(data)
    assert Account.verify(account2.public_key, data, signature) is False


def test_verify_with_different_signature():
    account = Account()
    data = {"id": "foo", "value": 1000}
    invalid_signature = (123, 456)
    assert Account.verify(account.public_key, data, invalid_signature) is False