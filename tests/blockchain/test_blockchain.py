import time
import pytest
from blockchain.blockchain import Blockchain, Block
from transaction.transaction_queue import TransactionQueue
from store.state import State
from utils.keccak_hash import keccak_hash


@pytest.fixture
def transaction_queue():
    return TransactionQueue()


@pytest.fixture
def transaction_series():
    return TransactionQueue().get_transaction_series()


@pytest.fixture
def state():
    return State()


@pytest.fixture
def blockchain(transaction_queue, transaction_series, state):
    bc = Blockchain(state)
    genesis_block = Block.forge_genesis_block(transaction_series, state)
    bc.add_block(genesis_block, transaction_queue)
    return bc


def test_blockchain_initialization(state):
    bc = Blockchain(state)
    assert bc.chain == []


def test_add_genesis_block(transaction_queue, transaction_series, state):
    bc = Blockchain(state)
    genesis_block = Block.forge_genesis_block(transaction_series, state)
    bc.add_block(genesis_block, transaction_queue)
    assert len(bc.chain) == 1
    assert bc.chain[0].parent_hash == "0" * 64
    assert bc.chain[0].beneficiary == "0" * 64
    assert bc.chain[0].number == 1
    assert bc.chain[0].timestamp == 1


def test_add_valid_block(blockchain, transaction_queue, transaction_series, state):
    last_block = blockchain.chain[-1]
    new_block = Block.forge_block(
        last_block, transaction_series, state, "validator_address"
    )
    blockchain.add_block(new_block, transaction_queue)
    assert len(blockchain.chain) == 2
    assert blockchain.chain[1].parent_hash == keccak_hash(
        last_block.get_block_header()
    )
    assert blockchain.chain[1].beneficiary == "validator_address"
    assert blockchain.chain[1].number == 2


def test_add_block_with_invalid_parent_hash(
    blockchain, transaction_queue, transaction_series, state
):
    last_block = blockchain.chain[-1]
    new_block = Block(
        "invalid_hash",
        "---beneficiary---",
        last_block.number + 1,
        time.time_ns(),
        transaction_series,
        state.get_state_root(),
        "-",
    )
    with pytest.raises(
        Exception,
        match=(
            "Cannot add block. Error in validating block: "
            "The parent hash must be the hash of the last block header"
        ),
    ):
        blockchain.add_block(new_block, transaction_queue)


def test_add_block_with_invalid_number(
    blockchain, transaction_queue, transaction_series, state
):
    last_block = blockchain.chain[-1]
    new_block = Block.forge_block(
        last_block, transaction_series, state, "validator_address"
    )
    new_block.number = 100
    with pytest.raises(
        Exception,
        match=(
            "Cannot add block. Error in validating block: "
            "The block number must only increase by 1"
        ),
    ):
        blockchain.add_block(new_block, transaction_queue)


def test_blockchain_to_json(
    blockchain, transaction_queue, transaction_series, state
):
    last_block = blockchain.chain[-1]
    new_block = Block.forge_block(
        last_block, transaction_series, state, "validator_address"
    )
    blockchain.add_block(new_block, transaction_queue)

    expected_json = [
        last_block.to_json(),
        new_block.to_json(),
    ]
    assert blockchain.to_json() == expected_json


def test_blockchain_from_json(
    blockchain, transaction_queue, transaction_series, state
):
    last_block = blockchain.chain[-1]
    new_block = Block.forge_block(
        last_block, transaction_series, state, "validator_address"
    )
    blockchain.add_block(new_block, transaction_queue)

    new_chain = Blockchain.from_json(blockchain.to_json())
    assert len(new_chain) == 2
    assert new_chain[0].parent_hash == "0" * 64
    assert new_chain[0].beneficiary == "0" * 64
    assert new_chain[0].number == 1
    assert new_chain[1].parent_hash == keccak_hash(
        new_chain[0].get_block_header()
    )
    assert new_chain[1].beneficiary == "validator_address"
    assert new_chain[1].number == 2


def test_replace_chain_with_valid_chain(
    blockchain, transaction_queue, transaction_series, state
):
    genesis_block = blockchain.chain[-1]
    new_block1 = Block.forge_block(
        genesis_block, transaction_series, state, "validator_address"
    )
    blockchain.add_block(new_block1, transaction_queue)

    new_block2 = Block.forge_block(
        blockchain.chain[-1], transaction_series, state, "validator_address"
    )
    blockchain.add_block(new_block2, transaction_queue)

    assert len(blockchain.chain) == 3

    new_block3 = Block.forge_block(
        blockchain.chain[-1], transaction_series, state, "validator_address"
    )
    new_chain = [
        genesis_block.to_json(),
        new_block1.to_json(),
        new_block2.to_json(),
        new_block3.to_json(),
    ]

    blockchain.replace_chain(Blockchain.from_json(new_chain))
    assert len(blockchain.chain) == 4

    assert blockchain.chain[1].parent_hash == keccak_hash(
        genesis_block.get_block_header()
    )
    assert blockchain.chain[1].beneficiary == "validator_address"
    assert blockchain.chain[1].number == 2

    assert blockchain.chain[2].parent_hash == keccak_hash(
        new_block1.get_block_header()
    )
    assert blockchain.chain[2].beneficiary == "validator_address"
    assert blockchain.chain[2].number == 3

    assert blockchain.chain[3].parent_hash == keccak_hash(
        new_block2.get_block_header()
    )
    assert blockchain.chain[3].beneficiary == "validator_address"
    assert blockchain.chain[3].number == 4


def test_replace_chain_with_invalid_chain(
    blockchain, transaction_queue, transaction_series, state
):
    genesis_block = blockchain.chain[-1]
    new_block1 = Block.forge_block(
        genesis_block, transaction_series, state, "validator_address"
    )
    blockchain.add_block(new_block1, transaction_queue)

    new_block2 = Block.forge_block(
        blockchain.chain[-1], transaction_series, state, "validator_address"
    )
    blockchain.add_block(new_block2, transaction_queue)

    assert len(blockchain.chain) == 3

    invalid_block = Block.forge_block(
        blockchain.chain[-2], transaction_series, state, "validator_address"
    )
    invalid_block.timestamp = time.time_ns()

    new_chain = [
        genesis_block.to_json(),
        new_block1.to_json(),
        new_block2.to_json(),
        invalid_block.to_json(),
    ]

    with pytest.raises(
        Exception,
        match=(
            "Cannot replace chain. Error in validating block: "
            "The parent hash must be the hash of the last block header"
        ),
    ):
        blockchain.replace_chain(Blockchain.from_json(new_chain))