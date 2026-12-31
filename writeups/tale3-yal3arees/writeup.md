# Tale3 Yal3arees

**Category:** Reverse Engineering · **Points:** 300 · **Author:** 0xm0n5t3r · 100 solves

A taxi meter that replays your route. Feed it the right 26 moves and it prints the corrected receipt with the flag.

## Challenge

> I was already late for my own wedding when I grabbed a taxi from Sweileh to Abdoun.
>
> The driver said, "Trust me, I know a shortcut."
>
> My bride just sent me a picture of the wedding cake. They've already cut it.
>
> The meter says 73,428 JOD, and the driver generously offered to knock off the 28.
>
> The trip log is gone, but the meter still remembers everything it needs.
>
> Can you reconstruct the exact route and dispute the fare before my wife files for divorce?

Handout: `tale3-yal3arees-player.zip` with `meter` (14,496-byte Linux ELF) and a `README.txt`. The README spells out the input: one uppercase string, 26 moves, `F` keeps your heading, `L` and `R` turn 90° before moving.

![the Tale3 Yal3arees challenge dialog](assets/tale3-yal3arees/01-challenge.png)

## Solution

`meter` is a stripped x86-64 ELF with one big `main` (about 230 instructions). It reads 26 characters, only `F`, `L` and `R` pass the check, and walks a 16×16 grid. You start at (2,3) heading east. Each move updates three accumulators from a 256-entry table in `.rodata`: the fare (`esi`, starts at 283), idle seconds (`ecx`) and wheel pulses (`r15d`). Stepping off the grid ends the run with "DISPUTE DENIED".

After the 26th move it checks the exact end state: position (9,10), heading east, fare 73,428, idle 2,288 s, 25,830 wheel pulses. Those numbers are all printed on the receipt, so the end state is known; only the route is missing.

3^26 routes is too many to brute force, so I split it in half: 13 moves forward from the start state (882,156 reachable states) and 13 moves backward from the required end state (1,001,233 states). The backward step is the forward update inverted: try the three moves, and for each one the `% 7` remainder check pins the previous idle counter. Exactly one state shows up on both sides.

![the 26-move route on the 16x16 grid](assets/tale3-yal3arees/02-route.png)

That gives the route `RFFLFLRRFFFFRRLFLFLFLRFFFF`: 26 moves from (2,3) to (9,10).

![the solver: 13 moves forward, 13 backward, one meeting state](assets/tale3-yal3arees/03-solver.png)

Replaying it in the binary prints the corrected receipt. The handout is a Linux ELF and this box is Windows, so the replay below is a rendered transcript from a unicorn run.

![the meter accepting the route and printing the flag](assets/tale3-yal3arees/04-replay.png)

The check is a 26-step stateful search over a lookup table, not an encoding, so the route has to come out of a script. If you don't have a disassembler installed, dogbolt.org decompiles `meter` in the browser (angr, Ghidra, Hex-Rays) and gives you the same `main`:

![dogbolt.org decompiling meter with angr, BinaryNinja, Ghidra and Hex-Rays](assets/tale3-yal3arees/07-dogbolt.png)

### The script

`solve.py` holds the meter's tables, one step forward and its inverse, then runs the meet-in-the-middle search.

```python
import struct
import sys
import time

from elftools.elf.elffile import ELFFile

BIN = "extracted/meter"
ro = ELFFile(open(BIN, "rb")).get_section_by_name(".rodata")
data, base = ro.data(), ro["sh_addr"]
T = struct.unpack("<256I", data[0x22A4 - base:0x22A4 - base + 1024])
T2 = list(data[0x2260 - base:0x2260 - base + 7])
DX = (0, 1, 0, -1)
DY = (-1, 0, 1, 0)
START = (2, 3, 1, 0x11B, 0, 0)
TARGET = (9, 10, 1, 0x11ED4, 0x8F0, 0x64E6)
N = 26
MOVES = "FRL"

def step(x, y, h, esi, ecx, r15, i, c):
    if c == 0:
        edi = 1
    elif c == 1:
        h = (h + 1) & 3
        edi = 2
    else:
        h = (h + 3) & 3
        edi = 0
    x += DX[h]
    y += DY[h]
    if x < 0 or y < 0 or x > 15 or y > 15:
        return None
    rem = ((ecx // 30) + x + 2 * edi + 3 * y) % 7
    r8 = T[(y * 16 + x + 17 * i + 43 * h + 29 * rem) & 0xFF]
    a = r8 & 0x1FFF
    esi += a + (a // 5 if esi > 35999 else 0)
    ecx = ((r8 >> 13) & 0xFF) + T2[rem] + ecx
    r15 += r8 >> 21
    return (x, y, h, esi, ecx, r15)

def back(x, y, h, esi, ecx, r15, i):
    out = []
    for c in (0, 1, 2):
        if c == 0:
            hp, edi = h, 1
        elif c == 1:
            hp, edi = (h + 3) & 3, 2
        else:
            hp, edi = (h + 1) & 3, 0
        xp, yp = x - DX[h], y - DY[h]
        if not (0 <= xp <= 15 and 0 <= yp <= 15):
            continue
        for rem in range(7):
            r8 = T[(y * 16 + x + 17 * i + 43 * h + 29 * rem) & 0xFF]
            a = r8 & 0x1FFF
            ecx_prev = ecx - ((r8 >> 13) & 0xFF) - T2[rem]
            if ecx_prev < 0:
                continue
            if ((ecx_prev // 30) + x + 2 * edi + 3 * y) % 7 != rem:
                continue
            r15_prev = r15 - (r8 >> 21)
            if r15_prev < 0:
                continue
            d = esi - a
            if d > 35999:
                esi_prev = d - a // 5
                if esi_prev <= 35999:
                    continue
            else:
                esi_prev = d
                if esi_prev < 0:
                    continue
            out.append(((xp, yp, hp, esi_prev, ecx_prev, r15_prev), c))
    return out

def main():
    half = N // 2
    t0 = time.time()
    fwd = {START: 0}
    pow3 = 1
    for i in range(half):
        nxt = {}
        for st, code in fwd.items():
            for c in (0, 1, 2):
                ns = step(*st, i, c)
                if ns is not None:
                    nxt.setdefault(ns, code + c * pow3)
        fwd = nxt
        pow3 *= 3
        if i + 1 == half:
            print(f"forward  {half} moves : {len(fwd):,} states", flush=True)

    levels = [{TARGET: None}]
    cur = {TARGET}
    for depth in range(1, N - half + 1):
        i = N - depth
        nxt = {}
        for st in cur:
            for pst, c in back(*st, i):
                if pst not in nxt:
                    nxt[pst] = (st, c)
        levels.append(nxt)
        cur = set(nxt)
        if depth == N - half:
            print(f"backward {N - half} moves : {len(nxt):,} states", flush=True)

    meet = cur & fwd.keys()
    print("meeting states    :", len(meet))
    sols = []
    for st in meet:
        code = fwd[st]
        fwd_moves = []
        for _ in range(half):
            fwd_moves.append(code % 3)
            code //= 3
        back_moves = []
        s = st
        for depth in range(N - half, 0, -1):
            s, c = levels[depth][s]
            back_moves.append(c)
        moves = fwd_moves + back_moves
        route = "".join(MOVES[m] for m in moves)
        sols.append(route)
        print("ROUTE:", route)
    return sols

if __name__ == "__main__":
    sols = main()
    print("total routes:", len(sols))
```

![solve.py part 1: the tables and one move forward / backward](assets/tale3-yal3arees/05-script-1.png)

![solve.py part 2: 13 moves forward, 13 backward, the meeting state](assets/tale3-yal3arees/06-script-2.png)

## Flag

```
0xV01D{RFFLFLRRFFFFRRLFLFLFLRFFFF}
```
