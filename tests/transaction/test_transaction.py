import pytest
from account.account import Account
from store.state import State
from transaction.transaction import Transaction, TRANSACTION_TYPE

GAS_LIMIT = 1


@pytest.fixture
def state():
    return State()


@pytest.fixture
def account():
    return Account()


def test_create_account_transaction(account):
    transaction = Transaction.create_account_transaction(account)
    assert transaction.data.get("type") == TRANSACTION_TYPE["CREATE_ACCOUNT"]
    assert transaction.data.get("account_data") == account.to_json()


def test_create_transact_transaction(account):
    recipient = Account()
    transaction = Transaction.create_transact_transaction(
        account, recipient.address, 50, GAS_LIMIT
    )
    assert transaction.data.get("type") == TRANSACTION_TYPE["TRANSACT"]
    assert transaction.account == account.address
    assert transaction.recipient == recipient.address
    assert transaction.value == 50


def test_validate_create_account_transaction_missing_field(account):
    transaction = Transaction.create_account_transaction(account)
    del transaction.data.get("account_data")["address"]
    with pytest.raises(
        Exception,
        match="The number of fields in the transaction data are invalid",
    ):
        Transaction.validate_create_account_transaction(transaction)


def test_validate_create_account_transaction_field_name_different(account):
    transaction = Transaction.create_account_transaction(account)
    account_data = account.to_json()
    transaction.data["account_data"] = {
        "new_address": account_data.get("address"),
        "public_key": account_data.get("public_key"),
        "balance": account_data.get("balance"),
        "stake": account_data.get("stake"),
    }
    with pytest.raises(
        Exception, match="unexpected in transaction's account data"
    ):
        Transaction.validate_create_account_transaction(transaction)


def test_validate_transact_transaction_invalid_recipient(state):
    sender = Account(200, 0)
    state.put_account(sender.address, sender.to_json())
    transaction = Transaction.create_transact_transaction(
        sender, "invalid_recipient", 50, GAS_LIMIT
    )
    with pytest.raises(Exception, match="Invalid recipient address"):
        Transaction.validate_transact_transaction(transaction, state)


def test_validate_transact_transaction_value_exceed_balance(state):
    sender = Account(10, 0)
    recipient = Account(0, 0)
    state.put_account(sender.address, sender.to_json())
    state.put_account(recipient.address, recipient.to_json())
    transaction = Transaction.create_transact_transaction(
        sender, recipient.address, 50, GAS_LIMIT
    )
    with pytest.raises(
        Exception, match="transaction value and gas fee exceeds the balance"
    ):
        Transaction.validate_transact_transaction(transaction, state)


def test_execute_transact_transaction(state):
    sender = Account(200, 100)
    recipient = Account(10, 0)
    state.put_account(sender.address, sender.to_json())
    state.put_account(recipient.address, recipient.to_json())
    transaction = Transaction.create_transact_transaction(
        sender, recipient.address, 50, GAS_LIMIT
    )
    Transaction.execute_transact_transaction(transaction, state)
    assert state.get_account(sender.address).get("balance") < 150
    assert state.get_account(sender.address).get("balance") >= 149
    assert state.get_account(sender.address).get("stake") == 100
    assert state.get_account(recipient.address).get("balance") == 60
    assert state.get_account(recipient.address).get("stake") == 0


def test_execute_create_account_transaction(state, account):
    transaction = Transaction.create_account_transaction(account)
    Transaction.execute_create_account_transaction(transaction, state)
    assert state.get_account(account.address) == account.to_json()


def test_validate_transact_transaction_value_and_gas_fee_exceed_balance(state):
    sender = Account(10, 0)
    recipient = Account(0, 0)
    state.put_account(sender.address, sender.to_json())
    state.put_account(recipient.address, recipient.to_json())
    transaction = Transaction.create_transact_transaction(
        sender, recipient.address, 9, 10
    )
    with pytest.raises(
        Exception, match="transaction value and gas fee exceeds the balance"
    ):
        Transaction.validate_transact_transaction(transaction, state)


def test_validate_transact_transaction_gas_limit_is_zero(state):
    sender = Account(10, 0)
    recipient = Account(0, 0)
    state.put_account(sender.address, sender.to_json())
    state.put_account(recipient.address, recipient.to_json())
    transaction = Transaction.create_transact_transaction(
        sender, recipient.address, 9, 0
    )
    with pytest.raises(
        Exception, match="Transaction gas limit must be more than 0"
    ):
        Transaction.validate_transact_transaction(transaction, state)


def test_create_validation_reward_transaction():
    transaction = Transaction.create_validation_reward_transaction(
        "recipient_address", 10
    )
    assert (
        transaction.data.get("type") == TRANSACTION_TYPE["VALIDATION_REWARD"]
    )
    assert transaction.recipient == "recipient_address"
    assert transaction.value == 10


def test_validate_validation_reward_transaction():
    transaction = Transaction.create_validation_reward_transaction(
        "recipient_address", -100
    )
    with pytest.raises(
        Exception, match="Transaction's gas fee must be a positive value"
    ):
        Transaction.validate_validation_reward_transaction(transaction)


def test_execute_validate_reward_transaction(state):
    state.put_account("recipient_address", {"balance": 0})
    transaction = Transaction.create_validation_reward_transaction(
        "recipient_address", 10
    )
    Transaction.execute_validation_reward_transaction(transaction, state)
    assert state.get_account("recipient_address").get("balance") == 10