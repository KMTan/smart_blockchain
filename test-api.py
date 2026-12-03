import json
import pprint
import requests

NODE_1_BASE_URL = "http://localhost:3000"
HTTP_REQUEST_HEADER = {"Content-Type": "application/json"}
REQUEST_SUCCESS = 200


def forge_genesis_block(base_url):
    url = f"{base_url}/blockchain/forge_genesis_block"
    response = requests.get(url, headers=HTTP_REQUEST_HEADER)
    try:
        if response.status_code == REQUEST_SUCCESS:
            print("Forging of genesis block was successful")
        else:
            raise Exception(f"Forging of genesis block was failed: {response.text}")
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


def main():
    response = forge_genesis_block(NODE_1_BASE_URL)
    print("\nforge_genesis_block:")
    pprint.pprint(response, depth=1)

    response = forge_block(NODE_1_BASE_URL)
    print("\nforge_block:")
    pprint.pprint(response, depth=1)


if __name__ == "__main__":
    main()