# Layer Cake

**Category:** Crypto · **Difficulty:** Easy · **Points:** 182 · **Author:** 3xMB · 199 solves

A closing note wrapped in five kitchen moves. The manifest weighs the cake after every layer, so the order and the two unknown counts can just be tried.

## Challenge

> Maroun the bakery's night clerk wrapped the day's closing note in his famous five-fold cake ritual. Every layer is one of his five kitchen moves, but he applied them in whatever order felt right, and he never wrote the order down.
>
> What he did write down is the manifest: after every layer he weighed the cake on the house scale and noted the reading. The scale's weighing rule is printed in `manifest.txt`. The finished cake is in `cake.txt`.
>
> Unwrap the cake layer by layer and read the closing note. It contains the flag.

Handout: `01-layer-cake-player.zip` with `cake.txt` (96 characters, one line), `manifest.txt` and `README.md`.

![the Layer Cake challenge dialog](assets/layer-cake/01-challenge.png)

## Solution

The scale reading is `L:AAAAA:WWWWW`: length, sum of character codes mod 99991, and the same sum weighted by 1-based position mod 99991. The manifest has six readings, one per layer, starting with the unwrapped note:

```
layer 0: 96:06977:46886
layer 1: 96:06977:37928
layer 2: 96:06977:32023
layer 3: 96:06977:32390
layer 4: 96:07119:42095
layer 5: 96:07119:48502
```

The length never changes, but `AAAAA` jumps from 6977 to 7119 between layer 3 and layer 4. That is the letter shift: the four position moves keep the sum of codes, the shift does not. So the shift is layer 4, and the other four moves are permutations that just shuffle the same 96 codes around.

Working backwards from `cake.txt` (layer 5, which weighs 96:07119:48502 as promised), each step tries every unused move (and for the rotate and the shift, every count) and keeps only the undo that lands on the previous layer's reading. Two sums mod 99991 make a false match essentially impossible, and the whole search is a few thousand string operations.

![unwrapping the cake layer by layer](assets/layer-cake/02-unwrap.png)

The order that comes out: `weave halves` → `rotate left 17` → `swap adjacent pairs` → `shift letters +11` → `reverse`. The note at layer 0 reads:

> CONGRATULATIONS BAKER THE COUNTER IS CLEAN AND THE FLAG IS 0xV01D{w31gh_th3_cr0wn} SERVE IT WARM

![the solver walking back through the layers](assets/layer-cake/03-solver.png)

Online tools only get partway here. In CyberChef, `Reverse`, `ROT13` with amount 15 (the shift back by 11) and `Find / Replace` with regex `(.)(.)` → `$2$1` (the pair swap) all reproduce their layers exactly, but CyberChef's `Rotate left` rotates bits rather than characters, and there is no weave/deinterleave operation at all. The order of the moves and the two counts still have to be searched against the manifest, which is what the script does.

![CyberChef: Reverse, ROT13 with amount 15 and the regex pair swap undo layers 5, 4 and 3](assets/layer-cake/05-cyberchef.png)

Run that chain on `cake.txt` and the 96-character output weighs 96:06977:32023, which is layer 2's reading in the manifest. Two undos are left (rotate left by 79, then weave), and CyberChef has neither.

### The script

`solve.py` tries every undo at each layer and keeps only the ones whose weight matches the previous manifest reading.

```python
import sys

cake = open("extracted/cake.txt", encoding="utf-8").read().rstrip("\n")
READ = {
    0: (96, 6977, 46886),
    1: (96, 6977, 37928),
    2: (96, 6977, 32023),
    3: (96, 6977, 32390),
    4: (96, 7119, 42095),
    5: (96, 7119, 48502),
}

def weigh(s):
    return len(s), sum(ord(c) for c in s) % 99991, sum((i + 1) * ord(c) for i, c in enumerate(s)) % 99991

def inv_reverse(s):
    return s[::-1]

def inv_swap(s):
    a = list(s)
    for i in range(0, len(a) - 1, 2):
        a[i], a[i + 1] = a[i + 1], a[i]
    return "".join(a)

def inv_rot(s, c):
    return s[c:] + s[:c]

def inv_shift(s, k):
    out = []
    for ch in s:
        if "A" <= ch <= "Z":
            out.append(chr((ord(ch) - 65 - k) % 26 + 65))
        elif "a" <= ch <= "z":
            out.append(chr((ord(ch) - 97 - k) % 26 + 97))
        else:
            out.append(ch)
    return "".join(out)

def inv_weave(s):
    return s[0::2] + s[1::2]

def candidates(s, move):
    if move == "rev":
        yield ("reverse", inv_reverse(s))
    elif move == "swap":
        yield ("swap-pairs", inv_swap(s))
    elif move == "rot":
        for c in range(1, len(s)):
            yield (f"rotate-left {c}", inv_rot(s, c))
    elif move == "shift":
        for k in range(1, 26):
            yield (f"shift-back {k}", inv_shift(s, k))
    elif move == "weave":
        yield ("weave", inv_weave(s))

MOVES = ["rev", "swap", "rot", "shift", "weave"]

def dfs(s, layer, used, trail):
    if layer == 0:
        return [(s, trail)]
    found = []
    for mv in MOVES:
        if mv in used:
            continue
        for name, cand in candidates(s, mv):
            if weigh(cand) == READ[layer - 1]:
                found += dfs(cand, layer - 1, used | {mv}, trail + [(layer - 1, name, cand)])
    return found

if __name__ == "__main__":
    assert weigh(cake) == READ[5], (weigh(cake), READ[5])
    sols = dfs(cake, 5, set(), [])
    print("solutions:", len(sols))
    for s, trail in sols:
        for layer, name, text in trail:
            print(f"layer {layer}  undo {name}")
        print()
        head, flag, tail = s.partition("0xV01D{")
        flag = flag + tail.split("}")[0] + "}"
        tail = tail.split("}", 1)[1]
        print("NOTE:", head.strip())
        print("     ", flag + tail)
```

![solve.py with each block labelled](assets/layer-cake/04-script.png)

## Flag

```
0xV01D{w31gh_th3_cr0wn}
```
