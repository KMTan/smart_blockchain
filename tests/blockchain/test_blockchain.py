import time
import pytest
from blockchain.blockchain import Blockchain, Block
from utils.keccak_hash import keccak_hash


@pytest.fixture
def blockchain():
    genesis_block = Block.forge_genesis_block()
    bc = Blockchain()
    bc.add_block(genesis_block)
    return bc


def test_blockchain_initialization():
    bc = Blockchain()
    assert bc.chain == []


def test_add_genesis_block():
    bc = Blockchain()
    genesis_block = Block.forge_genesis_block()
    bc.add_block(genesis_block)
    assert len(bc.chain) == 1
    assert bc.chain[0].parent_hash == "0" * 64
    assert bc.chain[0].beneficiary == "0" * 64
    assert bc.chain[0].number == 1
    assert bc.chain[0].timestamp == 1


def test_add_valid_block(blockchain):
    last_block = blockchain.chain[-1]
    new_block = Block.forge_block(last_block)
    blockchain.add_block(new_block)
    assert len(blockchain.chain) == 2
    assert blockchain.chain[-1].parent_hash == keccak_hash(last_block.get_block_header())
    assert blockchain.chain[-1].beneficiary == "---beneficiary---"
    assert blockchain.chain[-1].number == 2


def test_add_block_with_invalid_parent_hash(blockchain):
    last_block = blockchain.chain[-1]
    new_block = Block(
        "invalid_hash",
        "beneficiary",
        last_block.number + 1,
        time.time_ns(),
    )
    with pytest.raises(
        Exception, match="The parent hash must be the hash of the last block header"
    ):
        blockchain.add_block(new_block)


def test_add_block_with_invalid_number(blockchain):
    last_block = blockchain.chain[-1]
    new_block = Block.forge_block(last_block)
    new_block.number = 100
    with pytest.raises(
        Exception, match="The block number must only increase by 1"
    ):
        blockchain.add_block(new_block)


def test_blockchain_to_json(blockchain):
    last_block = blockchain.chain[-1]
    new_block = Block.forge_block(last_block)
    blockchain.add_block(new_block)

    expected_json = [
        last_block.to_json(),
        new_block.to_json(),
    ]
    assert blockchain.to_json() == expected_json


def test_blockchain_from_json(blockchain):
    last_block = blockchain.chain[-1]
    new_block = Block.forge_block(last_block)
    blockchain.add_block(new_block)

    new_chain = Blockchain.from_json(blockchain.to_json())
    assert len(new_chain) == 2
    assert new_chain[0].parent_hash == "0" * 64
    assert new_chain[0].beneficiary == "0" * 64
    assert new_chain[0].number == 1
    assert new_chain[1].parent_hash == keccak_hash(new_chain[0].get_block_header())
    assert new_chain[1].beneficiary == "---beneficiary---"
    assert new_chain[1].number == 2


def test_replace_chain_with_valid_chain(blockchain):
    genesis_block = blockchain.chain[-1]
    new_block1 = Block.forge_block(genesis_block)
    blockchain.add_block(new_block1)

    new_block2 = Block.forge_block(blockchain.chain[-1])
    blockchain.add_block(new_block2)

    assert len(blockchain.chain) == 3

    new_block3 = Block.forge_block(blockchain.chain[-1])
    new_chain = [
        genesis_block.to_json(),
        new_block1.to_json(),
        new_block2.to_json(),
        new_block3.to_json(),
    ]

    blockchain.replace_chain(Blockchain.from_json(new_chain))
    assert len(blockchain.chain) == 4

    assert blockchain.chain[1].parent_hash == keccak_hash(genesis_block.get_block_header())
    assert blockchain.chain[1].beneficiary == "---beneficiary---"
    assert blockchain.chain[1].number == 2

    assert blockchain.chain[2].parent_hash == keccak_hash(new_block1.get_block_header())
    assert blockchain.chain[2].beneficiary == "---beneficiary---"
    assert blockchain.chain[2].number == 3

    assert blockchain.chain[3].parent_hash == keccak_hash(new_block2.get_block_header())
    assert blockchain.chain[3].beneficiary == "---beneficiary---"
    assert blockchain.chain[3].number == 4


def test_replace_chain_with_invalid_chain(blockchain):
    genesis_block = blockchain.chain[-1]
    new_block1 = Block.forge_block(genesis_block)
    blockchain.add_block(new_block1)

    new_block2 = Block.forge_block(blockchain.chain[-1])
    blockchain.add_block(new_block2)

    assert len(blockchain.chain) == 3

    invalid_block = Block.forge_block(blockchain.chain[-2])
    invalid_block.timestamp = time.time_ns()

    new_chain = [
        genesis_block.to_json(),
        new_block1.to_json(),
        new_block2.to_json(),
        invalid_block.to_json(),
    ]

    with pytest.raises(
        Exception,
        match="Cannot replace chain. Error in validating block: The parent hash must be the hash of the last block header",
    ):
        blockchain.replace_chain(Blockchain.from_json(new_chain))