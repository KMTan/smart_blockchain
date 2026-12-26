from utils.keccak_hash import keccak_hash


class MerkleNode:
    def __init__(self, hash_value=None, left=None, right=None, parent=None):
        self.hash = hash_value
        self.left = left
        self.right = right
        self.parent = parent


class MerkleTree:
    def __init__(self, transaction_list):
        self.transaction_list = transaction_list
        self.leaves = [
            MerkleNode(transaction.get_hash())
            for transaction in self.transaction_list
        ]
        self.root = self.build_merkle_tree(self.leaves)

    def get_root_hash(self):
        return self.root.hash if self.root else None

    def build_merkle_tree(self, node_list):
        number_of_nodes = len(node_list)
        if not number_of_nodes:
            return None
        if number_of_nodes == 1:
            return node_list[0]

        parent_nodes = []
        for i in range(0, number_of_nodes, 2):
            left_node = node_list[i]
            right_node = (
                node_list[i + 1] if i + 1 < number_of_nodes else left_node
            )
            parent_hash = (
                keccak_hash(left_node.hash + right_node.hash)
                if i + 1 < number_of_nodes
                else keccak_hash(left_node.hash)
            )
            parent_node = MerkleNode(parent_hash, left_node, right_node)
            left_node.parent = parent_node
            right_node.parent = parent_node
            parent_nodes.append(parent_node)

        return self.build_merkle_tree(parent_nodes)