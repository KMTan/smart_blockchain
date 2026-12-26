from utils.keccak_hash import keccak_hash


class ProofOfStake:
    def __init__(self, validator_addresses, last_block_hash, state):
        self.validator_addresses = validator_addresses
        self.last_block_hash = last_block_hash
        self.state = state

    def select_validator(self):
        validator_stake = {}

        for address in self.validator_addresses:
            account_data = self.state.get_account(address)
            if account_data and account_data.get("stake") > 0:
                validator_stake[address] = account_data.get("stake")

        lots = []
        for address, stake in validator_stake.items():
            for i in range(stake):
                hash_data = keccak_hash(address + self.last_block_hash)
                for _ in range(i):
                    hash_data = keccak_hash(hash_data)
                lots.append({"address": address, "lot_hash": hash_data})

        if not len(lots):
            raise Exception(
                "No lots are available for selection, no stakes were deposited by validators"
            )

        winner_lot = None
        least_offset = None
        reference_hash_int_value = int(keccak_hash(self.last_block_hash), 16)

        for lot in lots:
            lot_int_value = int(lot.get("lot_hash"), 16)
            offset = abs(lot_int_value - reference_hash_int_value)
            if least_offset is None or offset < least_offset:
                least_offset = offset
                winner_lot = lot

        return winner_lot.get("address")


def main():
    import random
    import string
    from store.state import State
    from account.account import Account

    state = State()
    validator_1 = Account(1000, 30)
    validator_2 = Account(1000, 100)
    validator_3 = Account(1000, 30)

    state.put_account(validator_1.address, validator_1.to_json())
    state.put_account(validator_2.address, validator_2.to_json())
    state.put_account(validator_3.address, validator_3.to_json())

    winner_validator_1 = winner_validator_2 = winner_validator_3 = 0

    validator_addresses = [
        validator_1.address,
        validator_2.address,
        validator_3.address,
    ]

    for i in range(100):
        random_string = "".join(
            random.choice(string.ascii_lowercase) for _ in range(64)
        )

        proof_of_stake = ProofOfStake(
            validator_addresses, keccak_hash(random_string), state
        )
        validator = proof_of_stake.select_validator()

        if validator == validator_1.address:
            winner_validator_1 += 1
        elif validator == validator_2.address:
            winner_validator_2 += 1
        elif validator == validator_3.address:
            winner_validator_3 += 1

    print(f"Validator 1 won : {winner_validator_1}")
    print(f"Validator 2 won : {winner_validator_2}")
    print(f"Validator 3 won : {winner_validator_3}")


if __name__ == "__main__":
    main()