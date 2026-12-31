# Vending Machine

**Category:** Crypto · **Difficulty:** Medium · **Points:** 120 · **Author:** 3xMB · 190 solves

A 12-position drum, four buttons, and one intact receipt: 66 printed symbols and the final drum position. Rebuilding the button sequence is a walk through a 12-state machine.

## Challenge

> The lobby vending machine, a KOBRA-12, is an old beast: twelve drum positions and four chunky buttons. The service manual (`spec.md`) says the drum never forgets - every button turns it in a fixed, reversible way, and every vend prints one symbol on the receipt tape.
>
> Last night someone held a very long session at the machine. The night log (`session.log`) is full of the usual junk, but one receipt block is intact: the printed symbols, in order, and the drum position at the end of the session. Nobody wrote down where the drum started.
>
> The button sequence was the message. Recover it.

Handout: `03-vending-machine-player.zip` with `spec.md` (the manual: turns, print table, digit rule) and `session.log` (drum-check junk around receipt block 7).

![the Vending Machine challenge dialog](assets/vending-machine/01-challenge.png)

## Solution

The manual gives everything needed:
- `BUTTON A/B/C/D` are four permutations of the 12 drum positions: pressing a button at position `s` moves the drum to `TURNS[b][s]`.
- `PRINT s` lists the symbol printed by each button at position `s` (A B C D order).
- Three presses make one character: `v = 16*d1 + 4*d2 + d3` with A=0 B=1 C=2 D=3, and `TABLE[v]` is the character.

Receipt block 7 is 66 symbols with final drum position 5. Since every button move is a permutation, the machine is reversible, and the only unknown is the start position (0-11). Work forwards over the symbols: from a set of possible positions, for each symbol try every button that prints it at that position and move to the new position. Starting from all 12 positions, exactly one 66-step path lands on position 5, and it starts at position 0.

![walking the drum: position, printed symbol, button, new position](assets/vending-machine/02-path.png)

That path gives the button sequence:

```
AAACABCBAAAAAABCBBCBDADBBCDBDCBBCCBCBDBABABCBADCCBCABDBDAABBBBACCA
```

Grouping it into triples and applying the digit rule:

![66 symbols -> 66 buttons -> 22 characters](assets/vending-machine/03-tape.png)

The 22 characters are the flag.

![solver output](assets/vending-machine/04-solver.png)

### The script

`solve.py` reads the receipt from the log, walks the 12 drum positions forward, then walks back from position 5 to get the buttons.

```python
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
```

![solve.py with each block labelled](assets/vending-machine/05-script.png)

It is a path search through the drum's 12 states, not a cipher, so CyberChef and dCode have nothing to apply to it.

## Flag

```
0xV01D{drum_t4pe_7s5k}
```
