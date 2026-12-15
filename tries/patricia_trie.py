import copy


class PatriciaTrie:
    def __init__(self):
        self.root = {}

    def to_json(self):
        return self.__dict__

    @staticmethod
    def from_json(trie_json):
        trie = PatriciaTrie()
        for key, value in trie_json.items():
            setattr(trie, key, value)
        return trie

    def put(self, key, value):
        child_root = self.root
        for char in key:
            if not child_root.get(char):
                child_root[char] = {}
            child_root = child_root[char]
        child_root["DATA"] = copy.deepcopy(value)

    def get(self, key):
        child_root = self.root
        for char in key:
            child_root = child_root.get(char)
            if not child_root:
                return None
        if child_root.get("DATA"):
            return child_root["DATA"]
        else:
            return None


def main():
    trie = PatriciaTrie()
    address = "abcdefg"
    data = {"balance": 100}
    trie.put(address, data)
    data_read = trie.get(address)
    print(f"Data read from Trie --> {data_read}")


if __name__ == "__main__":
    main()