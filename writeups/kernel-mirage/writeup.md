# Kernel Mirage

**Category:** Pwn · **Points:** 100 · **Author:** 0xV01D · Hard

A scheduling puzzle wrapped in a 30-second TCP gate. The handout has `puzzle.json`, `submit.py` and the 12 rounds. Each round asks for an interleaving of four five-instruction queues that lands three registers on a target modulo 65521. The 12 schedules are independent once the carried state is noted, and a meet in the middle at tick 10 finds one per round in about a minute.

## Challenge

> Four tasks share three registers. In each round, run each task's instructions in order and choose the interleaving that brings the registers to the required target at the end of the round.
>
> Start with registers R = [7,11,13]. Process the 12 rounds in order. Each round has four queues ops[0] through ops[3], each with five instructions. For each of the 20 ticks choose one queue ID and execute its next instruction. No queue may run more than five times. Instruction [i,j,a,b] updates only R[i] to (R[i] + a*R[j] + b) modulo 65521. After 20 ticks all three registers must equal target. Registers carry over, queue positions reset. Submit the 12 schedules concatenated into a flat array of 240 queue IDs. Any valid schedule wins.
>
> Solve offline with puzzle.json from the handout. Then connect to your team's own instance over TCP at the address shown in the Artifact box. Read the greeting and send one newline-terminated JSON array of integers within 30 seconds (at most 16384 bytes including the newline). The reply is Rejected or your flag.
>
> Flag format: 0xV01D{...}, unique to your team's instance.

![the Kernel Mirage challenge dialog](assets/kernel-mirage/00-challenge.png)

## The puzzle

One round has 4 queues of 5 instructions and 20 ticks, so every queue must run exactly five times. The number of possible schedules is

```
20! / (5!)^4 = 11,732,745,024
```

per round, which is too many to walk directly.

![one round: four queues, 20 ticks, and the register rule](assets/kernel-mirage/01-puzzle.png)

The important detail is that a round ends with `R == target`, and the next round starts from those same registers. So round 0 starts at `[7, 11, 13]`, round 1 starts at round 0's target, and so on. Queue positions reset each round, which makes the 12 rounds independent.

## Meet in the middle

Split a round at tick 10.

- Forward from the round start: 10 ticks give `4^10 = 1,048,576` walks, of which 965,832 never use a queue more than five times. Store each prefix keyed by its queue counts `c` and the register triple `R`.
- Backward from the target: undo 10 instructions. The update `R[i] = R[i] + a*R[j] + b` is invertible with `R[i] = R[i] - a*R[j] - b (mod 65521)`. Enumerate the suffix backwards with counts `d`, and look up a prefix whose counts are `c = 5 - d` and whose seam registers match.

The key packs the four base-6 counts and the three 16-bit registers into one integer:

```
key = (c0 + 6*c1 + 36*c2 + 216*c3) << 48 | R0 << 32 | R1 << 16 | R2
```

Many prefixes collapse to the same `(counts, R)` key. Across the 12 rounds the forward tables hold 1,255,939 distinct keys, between 66,630 and 169,242 per round. The backward walk hits the planted seam in 0.04 to 3.56 seconds per round, and the whole run takes about a minute.

![meet in the middle at tick 10](assets/kernel-mirage/02-mitm.png)

## The script

`solve.py` builds the forward table recursively, then walks backwards from the target, stopping at the first key that matches. A final replay checks that each schedule reaches its target and uses every queue exactly five times.

```python
import json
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
```

![solve.py top: forward table and backward lookup](assets/kernel-mirage/03-script-1.png)

![solve.py bottom: backward walk, replay check, and main block](assets/kernel-mirage/04-script-2.png)

![the run: 12 forward tables, 12 matches, all rounds verified](assets/kernel-mirage/05-run.png)

## The answer

The 12 schedules, in order:

| round | schedule |
| --- | --- |
| 0 | `12113033202320023011` |
| 1 | `23330310301122200211` |
| 2 | `12131130320223021300` |
| 3 | `21212002011200333331` |
| 4 | `13321120221100332030` |
| 5 | `21002333000313212211` |
| 6 | `12031220332330021110` |
| 7 | `31103103201033222210` |
| 8 | `03101132333002121220` |
| 9 | `31202121120333213000` |
| 10 | `03110232101133200322` |
| 11 | `10021011032032132332` |

Each row is 20 digits, every digit 0-3 appears exactly five times, and replaying the row from the carried state lands on that round's target. Concatenating the rows gives the flat array of 240 queue IDs written to `answer.json`.

![twelve schedules and the flat array](assets/kernel-mirage/06-answer.png)

Sent the JSON array to the team instance at `5.63.19.105:42407`:

![accepted: the instance prints the flag](assets/kernel-mirage/07-solved.png)

The service accepted the first array and returned the flag.

## Flag

```
0xV01D{harsh_trade_packs_plain_monk_trails_shelter}
```
