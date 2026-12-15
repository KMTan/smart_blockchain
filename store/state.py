from tries.patricia_trie import PatriciaTrie
from utils.keccak_hash import keccak_hash


class State:
    def __init__(self):
        self.state_trie = PatriciaTrie()

    def to_json(self):
        return {"state_trie": self.state_trie.to_json()}

    @staticmethod
    def from_json(state_json):
        state = State()
        state.state_trie = PatriciaTrie.from_json(state_json.get("state_trie"))
        return state

    def put_account(self, address, account_data):
        self.state_trie.put(address, {**account_data})

    def get_account(self, address):
        return self.state_trie.get(address)

    def get_state_root(self):
        return keccak_hash(self.state_trie.root)


def main():
    state = State()
    address = "foo"
    account_data = {"amount": 1000}
    print(f"state_root --> {state.get_state_root()}")
    state.put_account(address, account_data)
    print(f"account_data --> {state.get_account(address)}")
    print(f"state_json --> {state.to_json()}")
    print(f"state_root --> {state.get_state_root()}")


if __name__ == "__main__":
    main()