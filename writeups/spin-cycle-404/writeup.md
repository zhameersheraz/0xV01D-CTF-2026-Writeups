# Spin Cycle 404

**Category:** AI Security · **Points:** 136 · **Author:** 0xV01D · 57 solves (first blood Silent Hill)

The second room of the Midnight edition at `spin.voidteamjo.com`. Same VOID 120B host and the same 20-question budget shared with the other rooms, untouched here (20/20 left). The puzzle is a reversible state machine: one 20-command program has to drive two washers from their start state to a target state, and meet in the middle finds it.

## Challenge

> NASA lost $47 billion, two astronauts, and one suspiciously important sock. Two orbital washing machines are malfunctioning. Recover the exact sequence of commands that fixes both machines before humanity runs out of matching socks.
>
> challenge site: https://spin.voidteamjo.com

![the Spin Cycle 404 challenge dialog](assets/spin-cycle-404/00-challenge.png)

## The puzzle

Two drums, each a row of 15 socks (all 15 letters A-O once) plus a dial h in 0..10, and five 5-position loops A-E over positions 0..14. One program of 20 commands A-E, never the same letter twice in a row, runs identically on both drums. Match both end strings and both end dials.

| | start | end |
| --- | --- | --- |
| drum 1 | MHKDFNOGBLCIAEJ, h=8 | JECONGIDLMKFAHB, h=6 |
| drum 2 | KHFJNCIGEMBLODA, h=5 | KNIFEBGCLJMDOHA, h=7 |

The loops, in listed order: A `[5, 0, 13, 1, 2]`, B `[7, 10, 13, 14, 11]`, C `[11, 3, 4, 8, 0]`, D `[0, 6, 2, 11, 8]`, E `[9, 1, 5, 3, 4]`.

![the puzzle page at load: control deck, loops, flight manual, 3/3 tries](assets/spin-cycle-404/01-puzzle.png)

One command c on one drum with dial h:

1. Rotate the socks on loop c: h odd -> each sock moves to the next listed position, h even -> previous. Wrap around; the other 10 positions stay put.
2. Read the sock at the first listed position of the loop. Sock index = letter - A (A=0..O=14).
3. h = (old h + 1 + command index + sock index) mod 11, with command index A=0, B=1, C=2, D=3, E=4 ("both alphabets start A=0").

![one command on one washer: rotate by dial parity, read at the first position, update h](assets/spin-cycle-404/02-rule.png)

## Reversing it

The rule is a bijection on (15 socks, h) for each drum. The sock read sits at the first position of the after-state, so the sock index is known; old h = (new h - 1 - command - sock) mod 11, and its parity says which way the loop was rotated, so the rotation can be undone. Every command runs backwards.

That allows a meet in the middle. The program is 20 letters with no equal neighbours, 5 x 4^19 = 1.37 trillion programs, too many to walk. Split at command 10:

- Forward from both start drums: all 5 x 4^9 = 1,310,720 ten-command prefixes with no repeated neighbours, keyed by (drum 1 socks, drum 2 socks, h1, h2, last command). 1,294,310 keys survive collisions.
- Backward from both end drums: all 5 x 4^9 ten-command suffixes, undoing commands 19 down to 10.
- Join when the seam state after command index 9 matches and c9 != c10 (no repeated letter across the seam).

One program matches: `DACADEDCAB` | `ADABDADABA`.

![meet in the middle at command 10: 1.31M prefixes, 1.31M suffixes, one seam state, one program](assets/spin-cycle-404/03-search.png)

### The script

`solve.py` reads the drums and loops from the saved state, packs a state as 30 sock nibbles plus both dials and the last command, builds the forward table with a recursive walk that rotates and unrotates the 5-loop in place, then walks backwards from the end drums and looks each seam state up in the table. Finally it replays the program from the start on both drums and compares with the targets.

```python
import json

data = json.load(open("state.json"))["data"]
CYCLES = data["cycles"]
S1, H1 = data["start"][0]
S2, H2 = data["start"][1]
E1, EH1 = data["end"][0]
E2, EH2 = data["end"][1]


def vals(s):
    return [ord(c) - 65 for c in s]


def key_of(a1, a2, h1, h2):
    raw = bytes(a1) + bytes(a2)
    return (int.from_bytes(raw, "big") << 8) | (h1 << 4) | h2


def spin(a, loop, odd):
    o = [a[p] for p in loop]
    for j in range(5):
        a[loop[j]] = o[j - 1] if odd else o[(j + 1) % 5]


def unspin(a, loop, odd):
    o = [a[p] for p in loop]
    for j in range(5):
        a[loop[j]] = o[(j + 1) % 5] if odd else o[j - 1]


def forward():
    table = {}
    a1, a2 = vals(S1), vals(S2)

    def rec(t, last, h1, h2, code):
        if t == 10:
            table.setdefault((key_of(a1, a2, h1, h2) << 3) | last, code)
            return
        for c in range(5):
            if c == last:
                continue
            loop = CYCLES[c]
            spin(a1, loop, h1 & 1)
            spin(a2, loop, h2 & 1)
            nh1 = (h1 + 1 + c + a1[loop[0]]) % 11
            nh2 = (h2 + 1 + c + a2[loop[0]]) % 11
            rec(t + 1, c, nh1, nh2, code | (c << (3 * t)))
            unspin(a1, loop, h1 & 1)
            unspin(a2, loop, h2 & 1)

    rec(0, -1, H1, H2, 0)
    return table


def backward(table):
    a1, a2 = vals(E1), vals(E2)
    path = [0] * 20
    sols = []

    def rec(t, next_c, h1, h2):
        if t == 9:
            base = key_of(a1, a2, h1, h2) << 3
            for last in range(5):
                if last == next_c:
                    continue
                code = table.get(base | last)
                if code is not None:
                    head = [(code >> (3 * i)) & 7 for i in range(10)]
                    sols.append(head + path[10:20])
            return
        for c in range(5):
            if c == next_c:
                continue
            loop = CYCLES[c]
            oh1 = (h1 - 1 - c - a1[loop[0]]) % 11
            oh2 = (h2 - 1 - c - a2[loop[0]]) % 11
            unspin(a1, loop, oh1 & 1)
            unspin(a2, loop, oh2 & 1)
            path[t] = c
            rec(t - 1, c, oh1, oh2)
            spin(a1, loop, oh1 & 1)
            spin(a2, loop, oh2 & 1)

    rec(19, -1, EH1, EH2)
    return sols


def run(prog):
    res = []
    for s, h in ((S1, H1), (S2, H2)):
        a = vals(s)
        for ch in prog:
            c = ord(ch) - 65
            loop = CYCLES[c]
            spin(a, loop, h & 1)
            h = (h + 1 + c + a[loop[0]]) % 11
        res.append(("".join(chr(65 + v) for v in a), h))
    return res


table = forward()
print(f"forward states after 10 commands: {len(table)}")
sols = backward(table)
print(f"programs meeting in the middle: {len(sols)}")
for sol in sols:
    prog = "".join("ABCDE"[c] for c in sol)
    print(f"PROGRAM {prog}")
    for i, ((got, gh), (es, eh)) in enumerate(zip(run(prog), ((E1, EH1), (E2, EH2))), 1):
        ok = got == es and gh == eh
        print(f"drum {i}: {got} h={gh}  target {es} h={eh}  ok={ok}")
```

![solve.py top: state key, reversible rotation, forward table](assets/spin-cycle-404/04-script-1.png)

![solve.py bottom: backward walk, replay check, main](assets/spin-cycle-404/05-script-2.png)

![the run: 1,294,310 forward keys, 1 meeting program, both drums verified](assets/spin-cycle-404/06-run.png)

## The answer

- Program: `DACADEDCABADABDADABA`
- Seam state after command index 9 (c9 = B), reached from the start and from the end: drum 1 `HBLONEDCFMKGAJI` h=3, drum 2 `IHCFEKNBDJMGOAL` h=3.
- Replay from the start: drum 1 ends `JECONGIDLMKFAHB` h=6, drum 2 ends `KNIFEBGCLJMDOHA` h=7, both targets exact.

![the program, the seam state from both directions, and the two start/end pairs](assets/spin-cycle-404/07-answer.png)

Submitted the 20-letter program:

![accepted: the page shows Solved and the flag](assets/spin-cycle-404/08-solved.png)

The verifier accepted on the first try and returned the flag. Since the two halves cover every 20-letter program with no repeated neighbours, the meeting program is the only solution.

## Flag

```
0xV01D{d2bec8f5067882472d8d89a8f509c5dd0c36}
```
