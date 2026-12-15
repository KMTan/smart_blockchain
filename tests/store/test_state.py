from store.state import State


def test_state_put_get_account():
    state = State()
    address = "0x1"
    account_data = {"balance": 1000}

    state.put_account(address, account_data)
    new_account_data = state.get_account(address)

    assert account_data == new_account_data
    assert id(account_data) != id(new_account_data)


def test_state_to_json():
    state = State()
    state.put_account("0x1", {"balance": 100})
    state.put_account("0x2", {"balance": 200})

    state_json = state.to_json()

    assert isinstance(state_json, dict)
    assert "state_trie" in state_json.keys()
    assert isinstance(state_json["state_trie"], dict)


def test_state_from_json():
    state_json = {
        "state_trie": {
            "root": {
                "0": {
                    "x": {
                        "1": {"DATA": {"balance": 300}},
                        "2": {"DATA": {"balance": 400}},
                    }
                }
            }
        }
    }

    state = State.from_json(state_json)

    assert state.get_account("0x1") == {"balance": 300}
    assert state.get_account("0x2") == {"balance": 400}