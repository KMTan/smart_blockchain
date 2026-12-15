import json
import uuid
from account.account import Account
from utils.keccak_hash import keccak_hash

TRANSACTION_TYPE = {
    "CREATE_ACCOUNT": "CREATE_ACCOUNT",
    "DEPOSIT_STAKE": "DEPOSIT_STAKE",
    "TRANSACT": "TRANSACT",
}


class Transaction:
    def __init__(
        self,
        id=None,
        account=None,
        recipient=None,
        value=None,
        data=None,
        signature=None,
    ):
        self.id = id or str(uuid.uuid4())
        self.account = account or "-"
        self.recipient = recipient or "-"
        self.value = value or 0
        self.data = data or "-"
        self.signature = signature or "-"

    def to_json(self):
        return self.__dict__

    @staticmethod
    def from_json(transaction_json):
        return Transaction(**transaction_json)

    @staticmethod
    def create_account_transaction(account):
        return Transaction(
            data={
                "type": TRANSACTION_TYPE["CREATE_ACCOUNT"],
                "account_data": account.to_json(),
            }
        )

    @staticmethod
    def create_transact_transaction(account, recipient, value):
        transaction_data = {
            "account": account.address,
            "recipient": recipient,
            "value": value,
            "data": {
                "type": TRANSACTION_TYPE["TRANSACT"],
            },
        }
        return Transaction(
            **transaction_data,
            signature=account.sign(keccak_hash(json.dumps(transaction_data))),
        )

    @staticmethod
    def validate_create_account_transaction(transaction):
        expected_account_data_fields = set(Account().to_json().keys())
        fields = set(transaction.data.get("account_data").keys())

        if len(fields) != len(expected_account_data_fields):
            raise Exception(
                "The number of fields in the transaction data are invalid"
            )

        for field in fields:
            if field not in expected_account_data_fields:
                raise Exception(
                    f"Field '{field}' is unexpected in transaction's account data"
                )


    @staticmethod
    def validate_transact_transaction(transaction, state):
        sender_address = transaction.account
        transaction_data = {
            "account": sender_address,
            "recipient": transaction.recipient,
            "value": transaction.value,
            "data": transaction.data,
        }
        signature = transaction.signature
        account_data = state.get_account(sender_address)

        if not account_data:
            raise Exception(
                "Invalid sender account address no account information found"
            )

        if not Account.verify(
            account_data.get("public_key"),
            keccak_hash(json.dumps(transaction_data)),
            signature,
        ):
            raise Exception(f"Transaction {transaction.id} Invalid Signature")

        if not state.get_account(transaction.recipient):
            raise Exception(
                f"Invalid recipient address: {transaction.recipient}"
            )

        account_balance = account_data.get("balance")
        if transaction.value > account_balance:
            raise Exception(
                f"Transaction: {transaction.id} "
                f"transaction value exceeds the balance: {account_balance}"
            )

    @staticmethod
    def execute_create_account_transaction(transaction, state):
        account_data = transaction.data.get("account_data")
        address = account_data.get("address")
        state.put_account(address, account_data)

    @staticmethod
    def execute_deposit_stake_transaction(transaction, state):
        sender_address = transaction.account
        account_data = state.get_account(sender_address)
        value = transaction.value
        account_data["balance"] -= value
        account_data["stake"] += value
        state.put_account(sender_address, account_data)

    @staticmethod
    def execute_transact_transaction(transaction, state):
        sender_address = transaction.account
        recipient_address = transaction.recipient
        sender_account_data = state.get_account(sender_address)
        recipient_account_data = state.get_account(recipient_address)
        value = transaction.value
        sender_account_data["balance"] -= value
        recipient_account_data["balance"] += value
        state.put_account(sender_address, sender_account_data)
        state.put_account(recipient_address, recipient_account_data)

    @staticmethod
    def validate_transaction_series(transaction_series, state):
        for transaction in [
            Transaction.from_json(transaction_json)
            for transaction_json in transaction_series
        ]:
            if transaction.data.get("type") == TRANSACTION_TYPE["CREATE_ACCOUNT"]:
                Transaction.validate_create_account_transaction(transaction)
            if transaction.data.get("type") == TRANSACTION_TYPE["DEPOSIT_STAKE"]:
                Transaction.validate_deposit_stake_transaction(
                    transaction, state
                )
            if transaction.data.get("type") == TRANSACTION_TYPE["TRANSACT"]:
                Transaction.validate_transact_transaction(transaction, state)

    @staticmethod
    def execute_transaction_series(transaction_series, state):
        for transaction in [
            Transaction.from_json(transaction_json)
            for transaction_json in transaction_series
        ]:
            if transaction.data.get("type") == TRANSACTION_TYPE["CREATE_ACCOUNT"]:
                Transaction.execute_create_account_transaction(
                    transaction, state
                )
            if transaction.data.get("type") == TRANSACTION_TYPE["DEPOSIT_STAKE"]:
                Transaction.execute_deposit_stake_transaction(
                    transaction, state
                )
            if transaction.data.get("type") == TRANSACTION_TYPE["TRANSACT"]:
                Transaction.execute_transact_transaction(transaction, state)