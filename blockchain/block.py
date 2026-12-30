import time
from config import TRANSACTION_TYPE
from interpreter.opcode_interpreter import OpcodeInterpreter
from utils.keccak_hash import keccak_hash
from transaction.transaction import Transaction
from tries.merkle_tree import MerkleTree


class Block:
    def __init__(
        self,
        parent_hash,
        beneficiary,
        number,
        timestamp,
        transaction_series,
        state_root,
        transaction_root,
    ):
        self.parent_hash = parent_hash
        self.beneficiary = beneficiary
        self.number = number
        self.timestamp = timestamp
        self.transaction_series = transaction_series
        self.state_root = state_root
        self.transaction_root = transaction_root

    def __repr__(self):
        return f"Block({self.__dict__})"

    def get_block_header(self):
        return {
            key: value
            for key, value in self.__dict__.items()
            if key != "transaction_series"
        }

    def to_json(self):
        return self.__dict__

    @staticmethod
    def from_json(block_json):
        return Block(**block_json)

    @staticmethod
    def forge_genesis_block(transaction_series, state):
        transaction_trie = MerkleTree(
            [
                Transaction.from_json(transaction_json)
                for transaction_json in transaction_series
            ]
        )
        return Block(
            parent_hash="0" * 64,
            beneficiary="0" * 64,
            number=1,
            timestamp=1,
            transaction_series=transaction_series,
            state_root=state.get_state_root(),
            transaction_root=transaction_trie.get_root_hash(),
        )

    @staticmethod
    def forge_block(last_block, transaction_series, state, validator_address):
        last_block_header = last_block.get_block_header()
        transaction_list = [
            Transaction.from_json(transaction_json)
            for transaction_json in transaction_series
        ]
        total_fee = sum(
            [transaction.gas_fee for transaction in transaction_list]
        )

        # Extract the smart contract's transaction gas fees
        smart_contract_gas_fee = 0
        for transaction in transaction_list:
            if transaction.data.get("type") == TRANSACTION_TYPE["TRANSACT"]:
                recipient_account_data = state.get_account(
                    transaction.recipient
                )
                code_hash = recipient_account_data.get("code_hash")
                if code_hash:
                    smart_contract_gas_fee += OpcodeInterpreter.get_gas_usage(
                        recipient_account_data.get("code")
                    )

        total_fee += smart_contract_gas_fee

        if total_fee > 0:
            validation_reward_transaction = (
                Transaction.create_validation_reward_transaction(
                    validator_address, total_fee
                )
            )
            transaction_series.append(validation_reward_transaction.to_json())
            transaction_list.append(validation_reward_transaction)

        transaction_trie = MerkleTree(transaction_list)

        return Block(
            parent_hash=keccak_hash(last_block_header),
            beneficiary=validator_address,
            number=last_block_header["number"] + 1,
            timestamp=time.time_ns(),
            transaction_series=transaction_series,
            state_root=state.get_state_root(),
            transaction_root=transaction_trie.get_root_hash(),
        )

    @staticmethod
    def is_valid_block(last_block, block, state):
        if last_block is None:
            if keccak_hash(block.get_block_header()) != keccak_hash(
                Block.forge_genesis_block(
                    block.transaction_series, state
                ).get_block_header()
            ):
                raise Exception(
                    "The genesis block hash must be the hash of the genesis block header"
                )
            else:
                return

        last_block_header = last_block.get_block_header()
        block_header = block.get_block_header()

        if keccak_hash(last_block_header) != block_header["parent_hash"]:
            raise Exception(
                "The parent hash must be the hash of the last block header"
            )

        if block_header["number"] != last_block_header["number"] + 1:
            raise Exception("The block number must only increase by 1")

        Transaction.validate_transaction_series(
            block.transaction_series, state, block.transaction_root
        )

    @staticmethod
    def execute_block_transaction_series(block, state):
        Transaction.execute_transaction_series(block.transaction_series, state)