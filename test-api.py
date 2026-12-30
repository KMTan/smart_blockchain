import json
import pprint
import requests

NODE_1_BASE_URL = "http://localhost:3000"
NODE_2_BASE_URL = "http://localhost:3100"
HTTP_REQUEST_HEADER = {"Content-Type": "application/json"}
REQUEST_SUCCESS = 200


def register_validator(base_url):
    url = f"{base_url}/account/register_validator"
    response = requests.get(url, headers=HTTP_REQUEST_HEADER)
    return json.loads(response.text)


def create_account(base_url):
    url = f"{base_url}/account/create"
    response = requests.get(url, headers=HTTP_REQUEST_HEADER)
    return json.loads(response.text)


def transact(base_url, to_account, amount, gas_limit):
    url = f"{base_url}/account/transact"
    request_data = {
        "recipient": to_account,
        "value": amount,
        "gas_limit": gas_limit,
    }
    response = requests.post(
        url, headers=HTTP_REQUEST_HEADER, json=request_data
    )
    return json.loads(response.text)


def get_balance(base_url, address):
    url = f"{base_url}/account/balance?address={address}"
    response = requests.get(url, headers=HTTP_REQUEST_HEADER)
    return json.loads(response.text)


def forge_genesis_block(base_url):
    url = f"{base_url}/blockchain/forge_genesis_block"
    response = requests.get(url, headers=HTTP_REQUEST_HEADER)
    try:
        if response.status_code == REQUEST_SUCCESS:
            print("Forging of genesis block was successful")
        else:
            raise Exception(
                f"Forging of genesis block was failed: {response.text}"
            )
    except Exception as e:
        print(e)
    return json.loads(response.text)


def forge_block(base_url):
    url = f"{base_url}/blockchain/forge_block"
    response = requests.get(url, headers=HTTP_REQUEST_HEADER)
    try:
        if response.status_code == REQUEST_SUCCESS:
            print("Forging of block was successful")
        else:
            raise Exception(f"Forging of block was failed: {response.text}")
    except Exception as e:
        print(e)
    return json.loads(response.text)


def create_smart_contract(base_url, code):
    url = f"{base_url}/account/create_smart_contract"
    request_data = {"code": code}
    response = requests.post(
        url, headers=HTTP_REQUEST_HEADER, json=request_data
    )
    return json.loads(response.text)


def main():
    data = {}

    response = register_validator(NODE_1_BASE_URL)
    print("\nregister_validator:")
    pprint.pprint(response)
    data["validator_address_node_1"] = response.get("address")

    response = register_validator(NODE_2_BASE_URL)
    print("\nregister_validator:")
    pprint.pprint(response)
    data["validator_address_node_2"] = response.get("address")

    response = forge_genesis_block(NODE_1_BASE_URL)
    print("\nforge_genesis_block:")
    pprint.pprint(response, depth=1)

    response = create_account(NODE_2_BASE_URL)
    print("\ncreate_account:")
    pprint.pprint(response)
    data["user_address_1"] = response.get("address")

    response = forge_block(NODE_1_BASE_URL)
    print("\nforge_block:")
    pprint.pprint(response, depth=1)

    for i in range(5):
        response = transact(NODE_2_BASE_URL, data.get("user_address_1"), 5, 2)
        print("\ntransact:")
        pprint.pprint(response)

        response = forge_block(NODE_1_BASE_URL)
        print("\nforge_block:")
        pprint.pprint(response, depth=1)

    code = [
        "PUSH",
        8,
        "PUSH",
        10,
        "PUSH",
        "k1234",
        "MUL",
        "SSTORE",
        "PUSH",
        "k1234",
        "SLOAD",
        "PUSH",
        4,
        "DIV",
        "STOP",
    ]
    response = create_smart_contract(NODE_1_BASE_URL, code)
    print("\ncreate_smart_contract:")
    pprint.pprint(response)
    data["smart_contract_address"] = response.get("code_hash")

    response = forge_block(NODE_2_BASE_URL)
    print("\nforge_block:")
    pprint.pprint(response, depth=1)

    response = transact(
        NODE_2_BASE_URL, data.get("smart_contract_address"), 0, 5
    )
    print("\ntransact (smart contract):")
    pprint.pprint(response)

    response = forge_block(NODE_1_BASE_URL)
    print("\nforge_block:")
    pprint.pprint(response, depth=1)

    response = get_balance(NODE_2_BASE_URL, data.get("user_address_1"))
    print("\nget_balance user_1:")
    pprint.pprint(response)

    response = get_balance(
        NODE_1_BASE_URL, data.get("validator_address_node_1")
    )
    print("\nget_balance validator_node_1:")
    pprint.pprint(response)

    response = get_balance(
        NODE_2_BASE_URL, data.get("validator_address_node_2")
    )
    print("\nget_balance validator_node_2:")
    pprint.pprint(response)


if __name__ == "__main__":
    main()