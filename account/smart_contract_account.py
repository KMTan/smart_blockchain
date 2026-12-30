from account.account import Account
from utils.keccak_hash import keccak_hash


class SmartContractAccount(Account):
    def __init__(self, code):
        super().__init__()
        self.code = code
        self.code_hash = ""
        self.generate_code_hash()

    def generate_code_hash(self):
        if len(self.code):
            code_str = "".join(str(self.code))
            self.code_hash = keccak_hash(self.address + code_str)

    def to_json(self):
        return {
            "address": self.address,
            "code_hash": self.code_hash,
            "code": self.code,
        }