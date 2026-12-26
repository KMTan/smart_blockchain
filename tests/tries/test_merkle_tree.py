import pytest
from utils.keccak_hash import keccak_hash
from tries.merkle_tree import MerkleNode, MerkleTree
from transaction.transaction import Transaction


class MockTransaction:
    def __init__(self, id, value):
        self.id = id
        self.value = value

    def get_hash(self):
        return keccak_hash(self.__dict__)


def test_single_node_merkle_tree():
    transaction = MockTransaction("123", 10)
    tree = MerkleTree([transaction])
    assert tree.get_root_hash() == transaction.get_hash()


def test_two_node_merkle_tree():
    trans_1 = MockTransaction("123", 10)
    trans_2 = MockTransaction("234", 20)
    tree = MerkleTree([trans_1, trans_2])
    assert tree.get_root_hash() == keccak_hash(
        trans_1.get_hash() + trans_2.get_hash()
    )


def test_three_node_merkle_tree():
    trans_1 = MockTransaction("123", 10)
    trans_2 = MockTransaction("234", 20)
    trans_3 = MockTransaction("678", 30)
    tree = MerkleTree([trans_1, trans_2, trans_3])

    left_node = MerkleNode(
        keccak_hash(trans_1.get_hash() + trans_2.get_hash())
    )
    right_node = MerkleNode(keccak_hash(trans_3.get_hash()))
    assert tree.get_root_hash() == keccak_hash(
        left_node.hash + right_node.hash
    )


def test_empty_merkle_tree():
    tree = MerkleTree([])
    assert tree.root is None
    assert tree.get_root_hash() is None


def test_validate_transaction_root():
    trans_1 = MockTransaction("123", 10)
    trans_2 = MockTransaction("234", 20)
    trans_3 = MockTransaction("678", 30)
    tree = MerkleTree([trans_1, trans_2, trans_3])

    trans_2.value = 100
    with pytest.raises(
        Exception, match="Transaction root hash does not match"
    ):
        Transaction.validate_transaction_root(
            [trans_1, trans_2, trans_3], tree.get_root_hash()
        )