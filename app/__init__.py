import sys
from random import randint
import requests
from flask import Flask
from blockchain.blockchain import Blockchain, Block
from network.p2pnode import P2pNode
from config import DEFAULT_HTTP_PORT, DEFAULT_HOST, DEFAULT_TCP_PORT

HTTP_PORT = DEFAULT_HTTP_PORT
NODE_TCP_PORT = DEFAULT_TCP_PORT
HTTP_ERROR_CODE = 400

if len(sys.argv) > 1:
    HTTP_PORT = int(sys.argv[1])
    NODE_TCP_PORT = randint(8001, 8999)

app = Flask(__name__)

blockchain = Blockchain()
node = P2pNode(DEFAULT_HOST, NODE_TCP_PORT, blockchain)


@app.route("/")
def route_root():
    return "~~~ Welcome to Smart Blockchain ~~~"


@app.route("/blockchain")
def route_blockchain():
    return blockchain.to_json()


@app.route("/blockchain/forge_genesis_block")
def route_blockchain_forge_genesis_block():
    try:
        if len(blockchain.chain):
            raise Exception("Genesis block already exist")

        genesis_block = Block.forge_genesis_block()
        if genesis_block:
            blockchain.add_block(genesis_block)
            node.broadcast_block(genesis_block)
            return genesis_block.to_json()
    except Exception as e:
        return {"error": str(e)}, HTTP_ERROR_CODE


@app.route("/blockchain/forge_block")
def route_blockchain_forge_block():
    try:
        if not len(blockchain.chain):
            raise Exception(
                "No genesis block found, use /blockchain/forge_genesis_block to forge the genesis block."
            )

        forged_block = Block.forge_block(blockchain.chain[-1])
        if forged_block:
            blockchain.add_block(forged_block)
            node.broadcast_block(forged_block)
            return forged_block.to_json()
    except Exception as e:
        return {"error": str(e)}, HTTP_ERROR_CODE


if HTTP_PORT != DEFAULT_HTTP_PORT:
    result = requests.get(f"http://{DEFAULT_HOST}:{DEFAULT_HTTP_PORT}/blockchain")
    try:
        result_blockchain = Blockchain.from_json(result.json())
        blockchain.replace_chain(result_blockchain)
        print("Synchronized blockchain with the default node")
    except Exception as e:
        print(f"Error in synchronizing chain: {e}")


app.run(port=HTTP_PORT)