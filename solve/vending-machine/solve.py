import os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "extracted", "session.log")

TURNS = {
    "A": [2, 11, 3, 7, 10, 0, 4, 8, 6, 1, 5, 9],
    "B": [7, 11, 6, 5, 3, 4, 8, 10, 2, 0, 1, 9],
    "C": [1, 8, 0, 2, 6, 9, 10, 3, 7, 4, 5, 11],
    "D": [7, 0, 8, 11, 5, 1, 4, 3, 6, 2, 10, 9],
}
PRINT = ["kkqq", "mkkm", "kkmq", "mkqm", "kqqq", "kkqq", "qmqm",
         "dmmd", "mmdm", "qqdd", "mkdd", "qqqk"]
BTN = "ABCD"
TABLE = "0123456789abcdefghijklmnopqrstuvwxyzVD_{} " + "#" * 22

def main():
    lines = open(LOG, encoding="utf-8").read().splitlines()
    symbols = next(l.split(":", 1)[1].strip() for l in lines if l.startswith("symbols:"))
    final = int(next(l.split(":", 1)[1] for l in lines if l.startswith("final drum position:")))
    print(f"receipt: {len(symbols)} symbols, final drum position {final}")

    cnt = [defaultdict(int) for _ in range(len(symbols) + 1)]
    for p in range(12):
        cnt[0][p] = 1
    for i, sym in enumerate(symbols):
        for s, c in cnt[i].items():
            for bi, b in enumerate(BTN):
                if PRINT[s][bi] == sym:
                    cnt[i + 1][TURNS[b][s]] += c
    print(f"paths ending at position {final}: {cnt[len(symbols)][final]}")

    pos = final
    seq = []
    for i in range(len(symbols), 0, -1):
        sym = symbols[i - 1]
        hit = None
        for s in range(12):
            for bi, b in enumerate(BTN):
                if PRINT[s][bi] == sym and TURNS[b][s] == pos and cnt[i - 1][s] > 0:
                    hit = (s, b)
        s, b = hit
        seq.append(b)
        pos = s
    seq.reverse()
    buttons = "".join(seq)
    print("start position:", pos)
    print("buttons:", buttons)

    digits = [BTN.index(b) for b in buttons]
    msg = "".join(TABLE[16 * digits[i] + 4 * digits[i + 1] + digits[i + 2]] for i in range(0, len(digits), 3))
    print("message:", msg)

if __name__ == "__main__":
    main()
