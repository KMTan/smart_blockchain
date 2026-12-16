import json
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import (
    decode_dss_signature,
    encode_dss_signature,
)
from cryptography.exceptions import InvalidSignature
from utils.keccak_hash import keccak_hash


class Account:
    def __init__(self, balance=None, stake=None):
        self.private_key = ec.generate_private_key(
            ec.SECP256K1(), default_backend()
        )
        self.public_key = (
            self.private_key.public_key()
            .public_bytes(
                encoding=serialization.Encoding.DER,
                format=serialization.PublicFormat.SubjectPublicKeyInfo,
            )
            .hex()
        )
        self.balance = balance or 0
        self.stake = stake or 0
        self.address = "0x" + keccak_hash(self.public_key)

    def to_json(self):
        return {
            "address": self.address,
            "public_key": self.public_key,
            "balance": self.balance,
            "stake": self.stake,
        }

    def sign(self, data):
        return decode_dss_signature(
            self.private_key.sign(
                json.dumps(data).encode("utf-8"), ec.ECDSA(hashes.SHA256())
            )
        )

    @staticmethod
    def verify(public_key, data, signature):
        public_key_bytes = bytes.fromhex(public_key)
        deserialized_public_key = serialization.load_der_public_key(
            public_key_bytes, default_backend()
        )
        (r, s) = signature
        try:
            deserialized_public_key.verify(
                encode_dss_signature(r, s),
                json.dumps(data).encode("utf-8"),
                ec.ECDSA(hashes.SHA256()),
            )
            return True
        except InvalidSignature:
            return False

    @staticmethod
    def get_account_balance(address, state):
        account_data = state.get_account(address)
        if account_data:
            return account_data.get("balance")
        else:
            raise Exception("Invalid account address")


def main():
    account = Account()
    data = {"address": 1234, "value": 1000}
    signature = account.sign(data)
    is_valid = Account.verify(account.public_key, data, signature)
    print(f"Is valid: {is_valid}")


if __name__ == "__main__":
    main()