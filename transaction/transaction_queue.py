class TransactionQueue:
    def __init__(self):
        self.transaction_queue = {}

    def add(self, transaction):
        self.transaction_queue[transaction.id] = transaction

    def get_transaction_series(self):
        return [
            transaction.to_json()
            for transaction in list(self.transaction_queue.values())
        ]

    def clear_forged_transaction(self, transaction_series):
        for transaction in transaction_series:
            self.transaction_queue.pop(transaction["id"], None)