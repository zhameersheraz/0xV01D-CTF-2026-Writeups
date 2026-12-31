# Clock Arithmetic

**Category:** Crypto · **Difficulty:** Medium · **Points:** 122 · **Author:** 3xMB · 189 solves

A Caesar machine whose shift grows by 9, 2, 5 on repeat. Three practice lines on the plaque give the whole shift sequence away.

## Challenge

> The town clockmaker built a letter machine that never sits still. Every time it prints a letter it turns its key once more, and each turn moves the next letter a little further than the last. His apprentice keeps a brass plaque with three practice lines from the same machine, the plain line above its printed twin. The machine starts fresh for every line; only letters move the key. The apprentice says the notches on the key repeat in threes.
>
> A long note from the machine sits in `message.txt`. Somewhere near the end it mentions the flag.

Handout: `02-clock-arithmetic-player.zip` with `plaque.txt` (three plain/printed pairs) and `message.txt` (one wrapped line).

![the Clock Arithmetic challenge dialog](assets/clock-arithmetic/01-challenge.png)

## Solution

Each practice line is plaintext above its printed twin, so the shift for every letter is just `printed − plain` mod 26. Taking the first line letter by letter (spaces don't count):

![plaque line 1: shifts and the 9, 2, 5 delta](assets/clock-arithmetic/02-plaque.png)

The first shift is 5, and the differences between consecutive shifts are `9, 2, 5, 9, 2, 5, ...`: the "notches repeat in threes". All three practice lines give exactly the same sequence, so the machine always starts from 5.

Three steps add `9 + 2 + 5 = 16` mod 26. Since `16 × 13 = 208 ≡ 0 (mod 26)`, the shift sequence comes back to 5 after `3 × 13 = 39` letters. So the machine is a Vigenère cipher with a 39-letter key made from those shifts (0 = A, 5 = F, 14 = O, ...):

```
FOQVEGLUWBKMRACHQSXGINWYDMOTCEJSUZIKPYA
```

Decrypting `message.txt` with that key (CyberChef's `Vigenère Decode`, or the same loop in Python) gives the note:

> THE CLOCKMAKER SAYS THE MACHINE NEVER FORGETS A SINGLE TURN AND THE FLAG IS 0xV01D{t1cks_h4ve_a_r3fr4in} WIND IT GENTLY

![CyberChef: Vigenere Decode with the 39-letter key gives the note and the flag](assets/clock-arithmetic/03-cyberchef.png)

![solver output](assets/clock-arithmetic/04-solver.png)

### The script

`solve.py` reads the three plaque pairs, works out the shift pattern and the key, then decrypts the note.

```python
import os

HERE = os.path.dirname(os.path.abspath(__file__))
EX = os.path.join(HERE, "extracted")

def shifts_from(plain, printed):
    p = [c for c in plain if c.isalpha()]
    c = [c for c in printed if c.isalpha()]
    assert len(p) == len(c)
    return [(ord(b.upper()) - ord(a.upper())) % 26 for a, b in zip(p, c)]

def main():
    lines = open(os.path.join(EX, "plaque.txt"), encoding="utf-8").read().split("\n")
    pairs = [(lines[0], lines[1]), (lines[3], lines[4]), (lines[6], lines[7])]
    first = None
    for i, (pl, pr) in enumerate(pairs, 1):
        sh = shifts_from(pl, pr)
        deltas = [(sh[j + 1] - sh[j]) % 26 for j in range(len(sh) - 1)]
        cycle = []
        for d in deltas:
            if d not in cycle:
                cycle.append(d)
        print(f"plaque {i}: shift[0]={sh[0]}  delta cycle = {cycle}")
        if first is None:
            first = (sh, cycle)
        else:
            assert first[0][: len(sh)] == sh and first[1] == cycle

    sh, cycle = first
    step_sum = sum(cycle) % 26
    period = 3
    while (period * step_sum) % 26 != 0:
        period += 3
    print(f"{len(cycle)} steps add {step_sum} (mod 26); {step_sum}*{period // 3} % 26 = 0  ->  period {period}")

    key_shifts = []
    s = sh[0]
    for i in range(period):
        key_shifts.append(s)
        s = (s + cycle[i % len(cycle)]) % 26
    key = "".join(chr(ord("A") + x) for x in key_shifts)
    print("key   =", key)

    msg = open(os.path.join(EX, "message.txt"), encoding="utf-8").read().strip()
    out, k = [], 0
    for ch in msg:
        if ch.isalpha():
            base = ord("A") if ch.isupper() else ord("a")
            out.append(chr((ord(ch) - base - key_shifts[k % period]) % 26 + base))
            k += 1
        else:
            out.append(ch)
    plain = "".join(out)
    cut = plain.index("0xV01D{")
    print("plain =", plain[:cut].rstrip())
    print("       ", plain[cut:])
    flag = plain[cut:].split("}")[0] + "}"
    print("FLAG  =", flag)

if __name__ == "__main__":
    main()
```

![solve.py with each block labelled](assets/clock-arithmetic/05-script.png)

## Flag

```
0xV01D{t1cks_h4ve_a_r3fr4in}
```
