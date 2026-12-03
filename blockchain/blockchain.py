from blockchain.block import Block


class Blockchain:
    def __init__(self):
        self.chain = []

    def to_json(self):
        return [block.to_json() for block in self.chain]

    @staticmethod
    def from_json(chain_json):
        return [Block.from_json(block) for block in chain_json]

    def replace_chain(self, chain):
        for i in range(len(chain)):
            block_index = i - 1
            block = chain[i]
            last_block = chain[block_index] if block_index >= 0 else None

            try:
                Block.is_valid_block(last_block, block)
                print(f"Validated block number: {block.number}")
            except Exception as e:
                raise Exception(f"Cannot replace chain. Error in validating block: {e}")

        self.chain = chain

    def add_block(self, block):
        try:
            if not len(self.chain):
                Block.is_valid_block(None, block)
            else:
                Block.is_valid_block(self.chain[-1], block)
            self.chain.append(block)
        except Exception as e:
            raise Exception(f"Cannot add block. Error in validating block: {e}")


def main():
    blockchain = Blockchain()
    genesis_block = Block.forge_genesis_block()
    blockchain.add_block(genesis_block)
    block = Block.forge_block(blockchain.chain[-1])
    blockchain.add_block(block)
    print(f"blockchain.chain: {blockchain.chain}")


if __name__ == "__main__":
    main()