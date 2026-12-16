import json
import time
import uuid
from threading import Thread
from p2pnetwork.node import Node
from blockchain.block import Block
from transaction.transaction import Transaction
from config import DEFAULT_HOST, DEFAULT_TCP_PORT

MESSAGE_TYPE = {
    "DISCOVERY": 1,
    "ADD_BLOCK": 2,
    "TRANSACTION": 3,
}


class P2pNode(Node):
    def __init__(self, host, port, blockchain, transaction_queue, id=None):
        super().__init__(host, port, id)
        self.host = host
        self.port = port
        self.blockchain = blockchain
        self.transaction_queue = transaction_queue
        self.start_p2p()

    def start_p2p(self):
        self.start()
        if self.port != DEFAULT_TCP_PORT:
            self.connect_with_node(DEFAULT_HOST, DEFAULT_TCP_PORT)

        discover_thread = Thread(target=self.peer_discovery_loop)
        discover_thread.start()

    def peer_discovery_loop(self):
        while True:
            self.broadcast_peer_discovery_message()
            time.sleep(10)

    def broadcast_peer_discovery_message(self):
        connected_peers = {}
        for node in self.all_nodes:
            connected_peers[node.id] = {
                "host": node.host,
                "port": node.port,
            }

        message = {
            "id": str(uuid.uuid4()),
            "message_type": MESSAGE_TYPE["DISCOVERY"],
            "data": {
                "connected_peers": connected_peers,
            },
        }
        self.send_to_nodes(json.dumps(message))

    def broadcast_block(self, block):
        message = {
            "id": str(uuid.uuid4()),
            "message_type": MESSAGE_TYPE["ADD_BLOCK"],
            "data": block.to_json(),
        }
        self.send_to_nodes(json.dumps(message))

    def broadcast_transaction(self, transaction):
        message = {
            "id": str(uuid.uuid4()),
            "message_type": MESSAGE_TYPE["TRANSACTION"],
            "data": transaction.to_json(),
        }
        self.send_to_nodes(json.dumps(message))

    def node_message(self, node, data):
        if data.get("message_type") == MESSAGE_TYPE["DISCOVERY"]:
            node_peers = data.get("data").get("connected_peers")

            for node_id in node_peers.keys():
                if (
                    node_id not in [n.id for n in self.all_nodes]
                    and node_id != self.id
                ):
                    host = node_peers.get(node_id).get("host")
                    port = node_peers.get(node_id).get("port")
                    print(
                        f"Current node {self.host}:{self.port} found new peer --> {host}:{port}"
                    )
                    success = self.connect_with_node(host, int(port))
                    if not success:
                        raise Exception(
                            f"Connection with peer node: {host}:{port} failed"
                        )

        elif data.get("message_type") == MESSAGE_TYPE["ADD_BLOCK"]:
            self.blockchain.add_block(
                Block.from_json(data.get("data")), self.transaction_queue
            )

        elif data.get("message_type") == MESSAGE_TYPE["TRANSACTION"]:
            self.transaction_queue.add(Transaction.from_json(data.get("data")))