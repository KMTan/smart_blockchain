from tries.patricia_trie import PatriciaTrie

STOP = "STOP"
ADD = "ADD"
MUL = "MUL"
SUB = "SUB"
DIV = "DIV"
MOD = "MOD"
LT = "LT"
GT = "GT"
EQ = "EQ"
AND = "AND"
OR = "OR"
SLOAD = "SLOAD"
SSTORE = "SSTORE"
PUSH = "PUSH"

OPCODE_GAS_MAP = {
    "STOP": 0,
    "ADD": 0.1,
    "MUL": 0.1,
    "SUB": 0.1,
    "DIV": 0.1,
    "MOD": 0.1,
    "LT": 0.1,
    "GT": 0.1,
    "EQ": 0.1,
    "AND": 0.1,
    "OR": 0.1,
    "SSTORE": 0.5,
    "SLOAD": 0.3,
    "PUSH": 0,
}


class Queue:
    def __init__(self):
        self.items = []

    def put(self, item):
        self.items.append(item)

    def get(self):
        if not self.is_empty():
            return self.items.pop(0)

    def is_empty(self):
        return len(self.items) == 0


class OpcodeInterpreter:
    def __init__(self, code):
        self.code = code
        self.program_counter = 0
        self.queue = Queue()
        self.storage = PatriciaTrie()

    @staticmethod
    def get_gas_usage(code):
        gas_usage = 0
        for opcode in code:
            gas_usage += OPCODE_GAS_MAP.get(opcode, 0)
        return gas_usage

    def step(self):
        opcode = self.code[self.program_counter]

        match opcode:
            case "STOP":
                self.program_counter += 1
                return False

            case "PUSH":
                self.program_counter += 1
                if self.program_counter == len(self.code):
                    raise Exception("The 'PUSH' instruction cannot be last")
                self.queue.put(self.code[self.program_counter])

            case (
                "ADD"
                | "SUB"
                | "MUL"
                | "DIV"
                | "MOD"
                | "LT"
                | "GT"
                | "EQ"
                | "AND"
                | "OR"
            ):
                a = self.queue.get()
                b = self.queue.get()

                if opcode == ADD:
                    self.queue.put(a + b)
                if opcode == SUB:
                    self.queue.put(a - b)
                if opcode == MUL:
                    self.queue.put(a * b)
                if opcode == DIV:
                    self.queue.put(a / b)
                if opcode == MOD:
                    self.queue.put(a % b)
                if opcode == LT:
                    self.queue.put(1 if a < b else 0)
                if opcode == GT:
                    self.queue.put(1 if a > b else 0)
                if opcode == EQ:
                    self.queue.put(1 if a == b else 0)
                if opcode == AND:
                    self.queue.put(a and b)
                if opcode == OR:
                    self.queue.put(a or b)

            case "SSTORE":
                key = self.queue.get()
                value = self.queue.get()
                self.storage.put(key, value)

            case "SLOAD":
                key = self.queue.get()
                value = self.storage.get(key)
                self.queue.put(value)

            case _:
                raise Exception(f"Invalid opcode: {opcode}")

        self.program_counter += 1

    def run(self):
        self.program_counter = 0
        while self.program_counter < len(self.code):
            self.step()

        return self.queue.get()


def main():
    try:
        code = [
            PUSH,
            6,
            PUSH,
            2,
            ADD,
            PUSH,
            10,
            PUSH,
            "key1234",
            MUL,
            SSTORE,
            PUSH,
            "key1234",
            SLOAD,
            STOP,
        ]
        interpreter = OpcodeInterpreter(code)
        result = interpreter.run()
        gas_usage = OpcodeInterpreter.get_gas_usage(code)

        print(f"results: {result}")
        print(f"gas usage: {gas_usage}")

    except Exception as e:
        print(e)


if __name__ == "__main__":
    main()