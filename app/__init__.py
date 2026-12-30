import sys
from random import randint
import requests
from flask import Flask, jsonify, make_response, request
from account.account import Account
from account.smart_contract_account import SmartContractAccount
from blockchain.blockchain import Blockchain, Block
from network.p2pnode import P2pNode
from pos.proof_of_stake import ProofOfStake
from store.state import State
from transaction.transaction import Transaction
from transaction.transaction_queue import TransactionQueue
from utils.keccak_hash import keccak_hash
from config import (
    DEFAULT_HTTP_PORT,
    DEFAULT_HOST,
    DEFAULT_TCP_PORT,
    TRANSACTION_TYPE,
    VALIDATOR_STARTING_BALANCE,
    VALIDATOR_STARTING_STAKE,
)

HTTP_PORT = DEFAULT_HTTP_PORT
NODE_TCP_PORT = DEFAULT_TCP_PORT
HTTP_ERROR_CODE = 400

target_host = None
target_tcp_port = None
target_http_port = None

if len(sys.argv) > 1:
    HTTP_PORT = int(sys.argv[1])
    NODE_TCP_PORT = randint(8001, 8999)

if len(sys.argv) > 2:
    target_host, target_tcp_port, target_http_port = sys.argv[2].split(":")

app = Flask(__name__)

state = State()
transaction_queue = TransactionQueue()
validator_account = Account(
    VALIDATOR_STARTING_BALANCE, VALIDATOR_STARTING_STAKE
)
blockchain = Blockchain(state)
node = P2pNode(
    DEFAULT_HOST,
    NODE_TCP_PORT,
    blockchain,
    transaction_queue,
    state,
    validator_account.address,
    target_host,
    target_tcp_port,
)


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

        transaction_list = [
            Transaction.from_json(transaction_json)
            for transaction_json in transaction_queue.get_transaction_series()
        ]

        if not transaction_list:
            raise Exception(
                "No transactions found for forging the genesis block"
            )

        if [
            transaction
            for transaction in transaction_list
            if transaction.data.get("type")
            != TRANSACTION_TYPE["CREATE_ACCOUNT"]
        ]:
            raise Exception(
                "Only create account transactions are allowed in the Genesis block"
            )

        if not [
            transaction
            for transaction in transaction_list
            if transaction.data.get("account_data").get("stake") > 0
        ]:
            raise Exception(
                "No transaction found for registering a validator! Cannot forge the Genesis block"
            )

        genesis_block = Block.forge_genesis_block(
            transaction_queue.get_transaction_series(), state
        )
        if genesis_block:
            blockchain.add_block(genesis_block, transaction_queue)
            node.broadcast_block(genesis_block)
            return genesis_block.to_json()
    except Exception as e:
        return {"error": str(e)}, HTTP_ERROR_CODE


@app.route("/blockchain/forge_block")
def route_blockchain_forge_block():
    try:
        if not len(blockchain.chain):
            raise Exception(
                "No genesis block found, use /blockchain/forge_genesis_block"
                " to forge the genesis block."
            )

        if len(transaction_queue.get_transaction_series()) == 0:
            raise Exception("No transaction available for forging a block")

        validator_addresses = [peer.id for peer in node.all_nodes]
        validator_addresses.append(node.id)

        proof_of_stake = ProofOfStake(
            validator_addresses,
            keccak_hash(blockchain.chain[-1].get_block_header()),
            state,
        )

        selected_validator = proof_of_stake.select_validator()
        print(f"selected validator --> {selected_validator}")

        if selected_validator != validator_account.address:
            node.broadcast_validate_block(selected_validator)
            return {"validator": selected_validator}
        else:
            print(f"I am the validator --> {selected_validator}")
            forged_block = Block.forge_block(
                blockchain.chain[-1],
                transaction_queue.get_transaction_series(),
                state,
                selected_validator,
            )

            if forged_block:
                blockchain.add_block(forged_block, transaction_queue)
                node.broadcast_block(forged_block)
                return forged_block.to_json()
    except Exception as e:
        return {"error": str(e)}, HTTP_ERROR_CODE


@app.route("/account/register_validator")
def route_account_register_validator_account():
    if not state.get_account(validator_account.address):
        transaction = Transaction.create_account_transaction(validator_account)
        transaction_queue.add(transaction)
        node.broadcast_transaction(transaction)
        return jsonify({"address": validator_account.address})
    else:
        response = make_response({"error": "Validator account already exists"})
        response.status_code = HTTP_ERROR_CODE
        return response


@app.route("/account/create")
def route_account_create():
    account = Account()
    transaction = Transaction.create_account_transaction(account)
    transaction_queue.add(transaction)
    node.broadcast_transaction(transaction)
    return jsonify({"address": account.address})


@app.route("/account/create_smart_contract", methods=["POST", "GET"])
def route_account_create_smart_contract():
    try:
        code = (
            request.args.get("code")
            or (request.get_json(silent=True) or {}).get("code")
            or ""
        )
        transaction = Transaction.create_smart_contract_transaction(
            SmartContractAccount(code)
        )
        transaction_queue.add(transaction)
        node.broadcast_transaction(transaction)
        response = transaction.data.get("account_data")
        return response
    except Exception as e:
        return {"error": str(e)}, HTTP_ERROR_CODE


@app.route("/account/transact", methods=["POST"])
def route_account_transact():
    request_data = request.get_json()
    recipient = request_data.get("recipient", None)
    recipient_account = state.get_account(recipient)
    gas_limit = request_data.get("gas_limit")

    try:
        if not recipient_account:
            raise Exception("Invalid recipient address")

        transaction = Transaction.create_transact_transaction(
            validator_account,
            recipient,
            request_data.get("value"),
            gas_limit,
        )
        transaction_queue.add(transaction)
        node.broadcast_transaction(transaction)
        return jsonify(transaction.to_json())
    except Exception as e:
        return {"error": str(e)}, HTTP_ERROR_CODE


@app.route("/account/balance")
def route_account_balance():
    try:
        address = request.args.get("address")
        balance = Account.get_account_balance(address, state)
        return jsonify({"address": address, "balance": balance})
    except Exception as e:
        return {"error": str(e)}, HTTP_ERROR_CODE


def request_sync(target_host, target_http_port):
    result = requests.get(
        f"http://{target_host}:{target_http_port}/blockchain"
    )
    try:
        result_blockchain = Blockchain.from_json(result.json())
        blockchain.replace_chain(result_blockchain)
        print(
            f"Synchronized blockchain with node {target_host}:{target_http_port}"
        )
    except Exception as e:
        print(f"Error in synchronizing chain: {e}")


if HTTP_PORT != DEFAULT_HTTP_PORT:
    if target_http_port:
        request_sync(target_host, target_http_port)
    else:
        request_sync(DEFAULT_HOST, DEFAULT_HTTP_PORT)
else:
    if target_http_port:
        request_sync(target_host, target_http_port)


app.run(port=HTTP_PORT)