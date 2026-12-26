import pytest
from blockchain.block import Block
from transaction.transaction_queue import TransactionQueue
from store.state import State
from utils.keccak_hash import keccak_hash


@pytest.fixture
def transaction_series():
    return TransactionQueue().get_transaction_series()


@pytest.fixture
def state():
    return State()


@pytest.fixture
def last_block(transaction_series, state):
    return Block.forge_genesis_block(transaction_series, state)


@pytest.fixture
def new_block(last_block, transaction_series, state):
    return Block.forge_block(
        last_block, transaction_series, state, "validator_address"
    )


def test_forge_gensis_block(transaction_series, state):
    genesis_block = Block.forge_genesis_block(transaction_series, state)
    assert genesis_block.parent_hash == "0" * 64
    assert genesis_block.beneficiary == "0" * 64
    assert genesis_block.number == 1
    assert genesis_block.timestamp == 1


def test_forge_block_success(last_block, transaction_series, state):
    forged_block = Block.forge_block(
        last_block, transaction_series, state, "validator_address"
    )
    assert forged_block.parent_hash == keccak_hash(last_block.get_block_header())
    assert forged_block.beneficiary == "validator_address"
    assert forged_block.number == last_block.number + 1
    assert isinstance(forged_block.timestamp, int)


def test_is_valid_block_genesis(transaction_series, state):
    assert (
        Block.is_valid_block(
            None, Block.forge_genesis_block(transaction_series, state), state
        )
        is None
    )


def test_is_valid_block_success(last_block, new_block, state):
    assert Block.is_valid_block(last_block, new_block, state) is None


def test_is_valid_block_invalid_parent_hash(last_block, new_block, state):
    new_block.parent_hash = "invalid parent hash"
    with pytest.raises(
        Exception, match="The parent hash must be the hash of the last block header"
    ):
        Block.is_valid_block(last_block, new_block, state)


def test_is_valid_block_invalid_block_number(last_block, new_block, state):
    new_block.number = last_block.number
    with pytest.raises(
        Exception, match="The block number must only increase by 1"
    ):
        Block.is_valid_block(last_block, new_block, state)


def test_block_to_json():
    parent_hash = "0" * 64
    beneficiary = "---beneficiary---"
    number = 1
    timestamp = 1620000000
    transaction_series = []
    state_root = "-"
    transaction_root = "-"

    block = Block(
        parent_hash,
        beneficiary,
        number,
        timestamp,
        transaction_series,
        state_root,
        transaction_root,
    )
    json_data = block.to_json()

    expected_json_data = {
        "parent_hash": parent_hash,
        "beneficiary": beneficiary,
        "number": number,
        "timestamp": timestamp,
        "transaction_series": [],
        "state_root": "-",
        "transaction_root": "-",
    }
    assert json_data == expected_json_data


def test_block_from_json():
    json_data = {
        "parent_hash": "0" * 64,
        "beneficiary": "---beneficiary---",
        "number": 1,
        "timestamp": 1620000000,
        "transaction_series": [],
        "state_root": "-",
        "transaction_root": "-",
    }
    new_block = Block.from_json(json_data)
    for key in json_data.keys():
        assert getattr(new_block, key) == json_data.get(key)