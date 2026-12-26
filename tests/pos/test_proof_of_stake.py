import pytest
from account.account import Account
from store.state import State
from pos.proof_of_stake import ProofOfStake


def test_select_validator_with_no_accounts():
    validator_addresses = []
    proof_of_stake = ProofOfStake(
        validator_addresses, "last_block_hash", State()
    )

    with pytest.raises(Exception, match="No lots are available for selection"):
        proof_of_stake.select_validator()


def test_select_validator_with_no_stake():
    validator = Account(1000, 0)

    state = State()
    state.put_account(validator.address, validator.to_json())

    validator_addresses = [validator.address]
    proof_of_stake = ProofOfStake(validator_addresses, "last_block_hash", state)

    with pytest.raises(Exception, match="No lots are available for selection"):
        proof_of_stake.select_validator()


def test_select_validator_with_one_stake():
    validator_1 = Account(1000, 0)
    validator_2 = Account(1000, 30)
    validator_3 = Account(1000, 0)

    state = State()
    state.put_account(validator_1.address, validator_1.to_json())
    state.put_account(validator_2.address, validator_2.to_json())
    state.put_account(validator_3.address, validator_3.to_json())

    validator_addresses = [
        validator_1.address,
        validator_2.address,
        validator_3.address,
    ]

    proof_of_stake = ProofOfStake(validator_addresses, "last_block_hash", state)
    winner = proof_of_stake.select_validator()
    assert winner == validator_2.address