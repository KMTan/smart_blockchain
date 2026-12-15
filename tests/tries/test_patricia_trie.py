from tries.patricia_trie import PatriciaTrie


def test_patricia_trie_put_get():
    trie = PatriciaTrie()
    key = "address1"
    value = {"balance": 1000, "stake": 100}
    trie.put(key, value)
    assert trie.get(key) == value

    key1 = "address1"
    value1 = {"balance": 6000, "stake": 123}
    key2 = "address2"
    value2 = {"balance": 5000, "stake": 200, "public_key": "public_key_value"}

    trie.put(key1, value1)
    trie.put(key2, value2)

    assert trie.get(key) != value
    assert trie.get(key1) == value1
    assert trie.get(key2) == value2


def test_patricia_trie_to_from_json():
    trie = PatriciaTrie()
    key = "address"
    value = {"balance": 3040, "stake": 50, "public_key": "public_key_value"}

    trie.put(key, value)
    trie_json = trie.to_json()
    new_trie = PatriciaTrie.from_json(trie_json)

    assert trie.root != {}
    assert trie.root == new_trie.root