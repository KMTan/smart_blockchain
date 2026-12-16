from blockchain.block import Block


class Blockchain:
    def __init__(self, state):
        self.chain = []
        self.state = state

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
                Block.is_valid_block(last_block, block, self.state)
                Block.execute_block_transaction_series(block, self.state)
                print(f"Validated block number: {block.number}")
            except Exception as e:
                raise Exception(
                    f"Cannot replace chain. Error in validating block: {e}"
                )

        self.chain = chain

    def add_block(self, block, transaction_queue):
        try:
            if len(self.chain) == 0:
                Block.is_valid_block(None, block, self.state)
            else:
                Block.is_valid_block(self.chain[-1], block, self.state)
            self.chain.append(block)
            Block.execute_block_transaction_series(block, self.state)
            transaction_queue.clear_forged_transaction(block.transaction_series)
        except Exception as e:
            raise Exception(
                f"Cannot add block. Error in validating block: {e}"
            )
