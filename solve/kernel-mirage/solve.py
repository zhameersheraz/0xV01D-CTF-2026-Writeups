import json
import sys
import time
from pathlib import Path

P = 65521
HALF = 10
ROUNDS = json.loads(Path(__file__).with_name("puzzle.json").read_text())["rounds"]


def solve_round(ops, start, target, idx):
    t0 = time.time()
    table = {}
    c = [0, 0, 0, 0]

    def forward(t, R, code):
        if t == HALF:
            cp = c[0] + 6 * c[1] + 36 * c[2] + 216 * c[3]
            key = (cp << 48) | (R[0] << 32) | (R[1] << 16) | R[2]
            table[key] = code
            return
        for q in range(4):
            if c[q] == 5:
                continue
            i, j, a, b = ops[q][c[q]]
            old = R[i]
            R[i] = (old + a * R[j] + b) % P
            c[q] += 1
            forward(t + 1, R, (code << 2) | q)
            c[q] -= 1
            R[i] = old

    forward(0, list(start), 0)
    print(f"round {idx:2d}: {len(table):6d} forward keys  ({time.time() - t0:.2f}s)", flush=True)

    d = [0, 0, 0, 0]
    found = None

    def backward(t, R, code):
        nonlocal found
        if found is not None:
            return
        if t == HALF:
            cp = (5 - d[0]) + 6 * (5 - d[1]) + 36 * (5 - d[2]) + 216 * (5 - d[3])
            key = (cp << 48) | (R[0] << 32) | (R[1] << 16) | R[2]
            pre = table.get(key)
            if pre is not None:
                found = (pre, code)
            return
        for q in range(4):
            if d[q] == 5:
                continue
            i, j, a, b = ops[q][4 - d[q]]
            old = R[i]
            R[i] = (old - a * R[j] - b) % P
            d[q] += 1
            backward(t + 1, R, (code << 2) | q)
            d[q] -= 1
            R[i] = old
            if found is not None:
                return

    t1 = time.time()
    backward(0, list(target), 0)
    if found is None:
        return None
    pre, post = found
    head = [(pre >> (2 * (HALF - 1 - k))) & 3 for k in range(HALF)]
    tail = [(post >> (2 * k)) & 3 for k in range(HALF)]
    seq = head + tail
    print(f"          {time.time() - t1:.2f}s backward, match {''.join(map(str, seq))}", flush=True)
    return seq


def replay(ops, start, seq):
    pos = [0, 0, 0, 0]
    R = list(start)
    for q in seq:
        i, j, a, b = ops[q][pos[q]]
        pos[q] += 1
        R[i] = (R[i] + a * R[j] + b) % P
    return R, pos


answer = []
R = [7, 11, 13]
for idx, rd in enumerate(ROUNDS):
    seq = solve_round(rd["ops"], R, rd["target"], idx)
    got, pos = replay(rd["ops"], R, seq)
    assert got == rd["target"] and pos == [5, 5, 5, 5]
    answer += seq
    R = rd["target"]

print("ALL 12 ROUNDS VERIFIED, 240 queue IDs")
Path(__file__).with_name("answer.json").write_text(json.dumps(answer, separators=(",", ":")))
print("wrote answer.json,", len(answer), "entries")
print(json.dumps(answer, separators=(",", ":")))
