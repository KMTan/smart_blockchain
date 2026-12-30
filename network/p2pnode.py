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
    "VALIDATE_BLOCK": 4,
}

MESSAGE_EXPIRE_DURATION = 5


class P2pNode(Node):
    def __init__(
        self,
        host,
        port,
        blockchain,
        transaction_queue,
        state,
        id=None,
        target_host=None,
        target_port=None,
    ):
        super().__init__(host, port, id)
        self.host = host
        self.port = port
        self.blockchain = blockchain
        self.transaction_queue = transaction_queue
        self.state = state
        self.received_messages = {}
        self.target_host = target_host
        self.target_port = int(target_port) if target_port is not None else None
        self.start_p2p()

    def start_p2p(self):
        self.start()
        if self.port != DEFAULT_TCP_PORT:
            if self.target_host is not None and self.target_port is not None:
                self.connect_with_node(self.target_host, self.target_port)
            else:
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

    def broadcast_validate_block(self, validator_address):
        message = {
            "id": str(uuid.uuid4()),
            "message_type": MESSAGE_TYPE["VALIDATE_BLOCK"],
            "data": {"validator_address": validator_address},
        }
        self.send_to_nodes(json.dumps(message))

    def node_message(self, node, data):
        message_id = data.get("id")
        if message_id in self.received_messages:
            return
        else:
            self.received_messages[message_id] = (
                time.time() + MESSAGE_EXPIRE_DURATION
            )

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

        elif data.get("message_type") == MESSAGE_TYPE["VALIDATE_BLOCK"]:
            validator_address = data.get("data").get("validator_address")
            if validator_address != self.id:
                return
            try:
                print(f"I am the validator --> {self.id}")
                forged_block = Block.forge_block(
                    self.blockchain.chain[-1],
                    self.transaction_queue.get_transaction_series(),
                    self.state,
                    validator_address,
                )
                if forged_block:
                    self.blockchain.add_block(
                        forged_block, self.transaction_queue
                    )
                    self.broadcast_block(forged_block)
            except Exception as e:
                print(f"Error forging block: {e}")

        self.purge_old_messages()

    def purge_old_messages(self):
        now = time.time()
        expired_msg_ids = [
            msg_id
            for msg_id, msg_ts in self.received_messages.items()
            if msg_ts < now
        ]
        for msg_id in expired_msg_ids:
            self.received_messages.pop(msg_id)