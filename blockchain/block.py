import time
from utils.keccak_hash import keccak_hash
from transaction.transaction import Transaction


class Block:
    def __init__(
        self,
        parent_hash,
        beneficiary,
        number,
        timestamp,
        transaction_series,
        state_root,
    ):
        self.parent_hash = parent_hash
        self.beneficiary = beneficiary
        self.number = number
        self.timestamp = timestamp
        self.transaction_series = transaction_series
        self.state_root = state_root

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
        return Block(
            parent_hash="0" * 64,
            beneficiary="0" * 64,
            number=1,
            timestamp=1,
            transaction_series=transaction_series,
            state_root=state.get_state_root(),
        )

    @staticmethod
    def forge_block(last_block, transaction_series, state):
        last_block_header = last_block.get_block_header()
        return Block(
            parent_hash=keccak_hash(last_block_header),
            beneficiary="---beneficiary---",
            number=last_block_header["number"] + 1,
            timestamp=time.time_ns(),
            transaction_series=transaction_series,
            state_root=state.get_state_root(),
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

        Transaction.validate_transaction_series(block.transaction_series, state)

    @staticmethod
    def execute_block_transaction_series(block, state):
        Transaction.execute_transaction_series(block.transaction_series, state)