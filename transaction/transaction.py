import json
import random
import uuid
from account.account import Account
from account.smart_contract_account import SmartContractAccount
from config import TRANSACTION_TYPE
from interpreter.opcode_interpreter import OpcodeInterpreter
from tries.merkle_tree import MerkleTree
from utils.keccak_hash import keccak_hash


class Transaction:
    def __init__(
        self,
        id=None,
        account=None,
        recipient=None,
        value=None,
        data=None,
        signature=None,
        gas_limit=None,
        gas_fee=None,
    ):
        self.id = id or str(uuid.uuid4())
        self.account = account or "-"
        self.recipient = recipient or "-"
        self.value = value or 0
        self.data = data or "-"
        self.signature = signature or "-"
        self.gas_limit = gas_limit or 0
        self.gas_fee = (
            gas_fee or random.uniform(0.2, 0.7) * self.gas_limit
        )  # gas_price * gas_limit

    def to_json(self):
        return self.__dict__

    def get_hash(self):
        return keccak_hash(self.to_json())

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
    def create_transact_transaction(account, recipient, value, gas_limit):
        transaction_data = {
            "account": account.address,
            "recipient": recipient,
            "value": value,
            "gas_limit": gas_limit,
            "data": {
                "type": TRANSACTION_TYPE["TRANSACT"],
            },
        }
        return Transaction(
            **transaction_data,
            signature=account.sign(keccak_hash(json.dumps(transaction_data))),
        )

    @staticmethod
    def create_validation_reward_transaction(validator_address, value):
        return Transaction(
            recipient=validator_address,
            value=value,
            data={"type": TRANSACTION_TYPE["VALIDATION_REWARD"]},
        )

    @staticmethod
    def create_smart_contract_transaction(account):
        transaction_data = {
            "account": account.address,
            "data": {
                "type": TRANSACTION_TYPE["CREATE_SMART_CONTRACT"],
                "account_data": account.to_json(),
            },
        }
        return Transaction(**transaction_data)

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
            "gas_limit": transaction.gas_limit,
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

        if transaction.gas_limit <= 0:
            raise Exception(
                f"Transaction: {transaction.id} - Transaction gas limit must be more than 0!"
            )

        recipient_account_data = state.get_account(transaction.recipient)
        code_hash = recipient_account_data.get("code_hash")
        if code_hash:
            transaction.gas_fee += OpcodeInterpreter.get_gas_usage(
                recipient_account_data.get("code")
            )

        if transaction.gas_limit < transaction.gas_fee:
            raise Exception(
                f"Transaction: {transaction.id} - "
                f"Transaction gas limit is less than the required gas fee: {transaction.gas_fee}"
            )

        account_balance = account_data.get("balance")
        if (transaction.value + transaction.gas_fee) > account_balance:
            raise Exception(
                f"transaction value and gas fee exceeds the balance: {account_balance} "
                f"Transaction: {transaction.id}"
            )

    @staticmethod
    def validate_validation_reward_transaction(transaction):
        if transaction.value < 0:
            raise Exception("Transaction's gas fee must be a positive value")

    @staticmethod
    def validate_transaction_root(transaction_list, transaction_root):
        merkle_tree = MerkleTree(transaction_list)
        if merkle_tree.get_root_hash() != transaction_root:
            raise Exception(
                "Transaction root hash does not match with the block's transaction root hash"
            )

    @staticmethod
    def validate_create_smart_contract_transaction(transaction):
        expected_account_data_fields = set(
            SmartContractAccount([]).to_json().keys()
        )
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

        if not transaction.data.get("account_data").get("code"):
            raise Exception("Smart contract's instruction list is empty!")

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
        gas_fee = transaction.gas_fee

        code_hash = recipient_account_data.get("code_hash")
        if code_hash:
            instruction_list = recipient_account_data.get("code")
            interpreter = OpcodeInterpreter(instruction_list)
            print(
                f"\nSmart Contract Code: {instruction_list}"
                f" - Result: {interpreter.run()}"
            )
            sender_account_data["balance"] -= gas_fee
        else:
            sender_account_data["balance"] -= value + gas_fee
            recipient_account_data["balance"] += value

        state.put_account(sender_address, sender_account_data)
        state.put_account(recipient_address, recipient_account_data)

    @staticmethod
    def execute_validation_reward_transaction(transaction, state):
        recipient_address = transaction.recipient
        value = transaction.value
        account_data = state.get_account(recipient_address)
        account_data["balance"] += value
        state.put_account(recipient_address, account_data)

    @staticmethod
    def execute_create_smart_contract_transaction(transaction, state):
        account_data = transaction.data.get("account_data")
        code_hash = account_data.get("code_hash")
        state.put_account(code_hash, account_data)

    @staticmethod
    def validate_transaction_series(
        transaction_series, state, transaction_root
    ):
        transaction_list = [
            Transaction.from_json(transaction_json)
            for transaction_json in transaction_series
        ]

        Transaction.validate_transaction_root(
            transaction_list, transaction_root
        )

        for transaction in transaction_list:
            if (
                transaction.data.get("type")
                == TRANSACTION_TYPE["CREATE_ACCOUNT"]
            ):
                Transaction.validate_create_account_transaction(transaction)
            if (
                transaction.data.get("type")
                == TRANSACTION_TYPE["DEPOSIT_STAKE"]
            ):
                Transaction.validate_deposit_stake_transaction(
                    transaction, state
                )
            if transaction.data.get("type") == TRANSACTION_TYPE["TRANSACT"]:
                Transaction.validate_transact_transaction(transaction, state)
            if (
                transaction.data.get("type")
                == TRANSACTION_TYPE["VALIDATION_REWARD"]
            ):
                Transaction.validate_validation_reward_transaction(transaction)
            if (
                transaction.data.get("type")
                == TRANSACTION_TYPE["CREATE_SMART_CONTRACT"]
            ):
                Transaction.validate_create_smart_contract_transaction(
                    transaction
                )

    @staticmethod
    def execute_transaction_series(transaction_series, state):
        for transaction in [
            Transaction.from_json(transaction_json)
            for transaction_json in transaction_series
        ]:
            if (
                transaction.data.get("type")
                == TRANSACTION_TYPE["CREATE_ACCOUNT"]
            ):
                Transaction.execute_create_account_transaction(
                    transaction, state
                )
            if (
                transaction.data.get("type")
                == TRANSACTION_TYPE["DEPOSIT_STAKE"]
            ):
                Transaction.execute_deposit_stake_transaction(
                    transaction, state
                )
            if transaction.data.get("type") == TRANSACTION_TYPE["TRANSACT"]:
                Transaction.execute_transact_transaction(transaction, state)
            if (
                transaction.data.get("type")
                == TRANSACTION_TYPE["VALIDATION_REWARD"]
            ):
                Transaction.execute_validation_reward_transaction(
                    transaction, state
                )
            if (
                transaction.data.get("type")
                == TRANSACTION_TYPE["CREATE_SMART_CONTRACT"]
            ):
                Transaction.execute_create_smart_contract_transaction(
                    transaction, state
                )