# Lighthouse Keeper

**Category:** Crypto · **Difficulty:** Hard · **Points:** 146 · **Author:** 3xMB · 177 solves

Two hundred nightly logs from a 12-position lamp. 179 follow the manual; 21 follow a second profile with the same shape. Find them, rewind to tick 5, and read the states as digits.

## Challenge

> The keeper of the Old Pier light keeps a nightly log: every few seconds the controller writes down the lamp's angle, shutter and gear. The controller is a simple, honest machine - the manual (`spec.md`) describes exactly how it steps from one tick to the next, and its steps can always be undone.
>
> Two hundred nights are in `nights.jsonl`. The keeper swears some nights feel wrong, like the lamp was breathing to a different rhythm, but the firmware tag is identical on every line and nothing looks obviously broken.
>
> `marks.txt` names the tick the keeper cares about. Read the lamp's full state at that tick on every night that misbehaves, in night order, and apply the digit rule from the manual.

Handout: `04-lighthouse-keeper-player.zip` with `spec.md`, `nights.jsonl` (200 lines, 9 samples each at ticks 14, 21, ..., 70) and `marks.txt` (marked tick: 5).

![the Lighthouse Keeper challenge dialog](assets/lighthouse-keeper/01-challenge.png)

## Solution

The manual's state is `(angle, shutter, gear)` with angle 0..11, shutter 0..2, gear 0..4, and each tick:

- `gear -> (gear + gs) mod 5`
- `shutter -> (shutter + ss) mod 3`
- `angle -> (angle + A*gear + B*shutter + C) mod 12`, using the new gear and shutter

The documented profile is `gs=1, ss=1, A=2, B=1, C=3`; the other profile has the same form with `gs=1..4, ss=1..2, A,B,C=0..11`.

Testing every night against the documented rule (stepping 7 ticks between the samples): 179 nights fit and 21 don't. Trying all 13,824 possible profiles on a bad night gives exactly one fit, `gs=2, ss=2, A=1, B=3, C=4`, and it fits all 21 bad nights and none of the good ones.

![200 nights: 179 follow the manual, 21 follow the other profile](assets/lighthouse-keeper/02-nights.png)

Every step is reversible: subtract the same terms using the state you are undoing from. Rewinding each bad night from its tick-14 sample to tick 5 (9 steps), then applying the digit rule `d = angle*15 + shutter*5 + gear` and `TABLE[d]`, gives 21 characters in night order.

![the 21 bad nights: state at tick 5, digit, character](assets/lighthouse-keeper/03-tape.png)

![solver output](assets/lighthouse-keeper/04-solver.png)

### The script

`solve.py` checks all 200 nights against the manual, fits the second profile on the bad ones, and rewinds them to tick 5.

```python
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
EX = os.path.join(HERE, "extracted")
TABLE = "0123456789abcdefghijklmnopqrstuvwxyz_{}VD"
DOC = (1, 1, 2, 1, 3)

def step(state, p, n=1):
    a, sh, g = state
    gs, ss, A, B, C = p
    for _ in range(n):
        g = (g + gs) % 5
        sh = (sh + ss) % 3
        a = (a + A * g + B * sh + C) % 12
    return (a, sh, g)

def back(state, p, n=1):
    a, sh, g = state
    gs, ss, A, B, C = p
    for _ in range(n):
        a = (a - A * g - B * sh - C) % 12
        sh = (sh - ss) % 3
        g = (g - gs) % 5
    return (a, sh, g)

def consistent(night, p):
    s = night["samples"]
    for i in range(len(s) - 1):
        st = step((s[i][1], s[i][2], s[i][3]), p, s[i + 1][0] - s[i][0])
        if st != (s[i + 1][1], s[i + 1][2], s[i + 1][3]):
            return False
    return True

def main():
    nights = [json.loads(l) for l in open(os.path.join(EX, "nights.jsonl"), encoding="utf-8") if l.strip()]
    nights.sort(key=lambda n: n["night"])
    bad = [n for n in nights if not consistent(n, DOC)]
    print(f"nights: {len(nights)}  (documented profile {len(nights) - len(bad)}, misbehaving {len(bad)})")
    print("bad nights:", " ".join(str(n["night"]) for n in bad))

    alt = None
    for gs in range(1, 5):
        for ss in range(1, 3):
            for A in range(12):
                for B in range(12):
                    for C in range(12):
                        if consistent(bad[0], (gs, ss, A, B, C)):
                            alt = (gs, ss, A, B, C)
    assert alt and all(consistent(n, alt) for n in bad)
    print(f"fitted profile: gs={alt[0]} ss={alt[1]} A={alt[2]} B={alt[3]} C={alt[4]}")

    marked = 5
    chars = []
    for n in bad:
        t0, a, sh, g = n["samples"][0]
        st = back((a, sh, g), alt, t0 - marked)
        d = st[0] * 15 + st[1] * 5 + st[2]
        chars.append(TABLE[d])
        print(f"  night {n['night']:3d}  state@{marked} = ({st[0]}, {st[1]}, {st[2]})  d = {d:2d}  ->  {TABLE[d]}")
    print("message:", "".join(chars))

if __name__ == "__main__":
    main()
```

![solve.py with each block labelled](assets/lighthouse-keeper/05-script.png)

Fitting 13,824 candidate profiles against 9 samples per night is not something CyberChef or dCode can do; that part is a script.

## Flag

```
0xV01D{b34c0n_9v2jm4}
```

