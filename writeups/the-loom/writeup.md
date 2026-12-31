# the loom

**Category:** Misc · **Points:** 154 · 54 solves

A 720×1280 preview that is a 4× nearest-neighbour upscale of a 180×320 grid of six flat hues. It is the tail of a brickwork cellular automaton: the rule isn't given, it is learned from the surviving rows, turns out to be invertible pair by pair, and one inverse step recovers the torn first row: 180 threads, 60 base-6 characters, one message. The twist is that the updated preview's message is not the flag the platform accepts: the record was re-released with the old recovered key, so the accepted flag is the earlier handout's message.

## First submit

The new preview decodes cleanly to `0xV01D{th3_l00m_r3m3mb3rs_wh4t_t1m3_unw0v3}`, but the platform answered `Flag rejected. Case remains open.` Adding the old team suffix (`_0f3251de`) was rejected too. The accepted flag is the old recovered key `0xV01D{th3_l00m_r3m3mb3rs_th1s_d4wn}` from the pre-update handout: the challenge record was re-released at 16:24 local on Dec 31 (first blood mast3rm1nds at 16:25:35, before the new gofile preview was uploaded at 16:37:28), so the flag at release was still the old message, with the dynamic tag removed.

![the updated challenge dialog](assets/the-loom/01-challenge.png)

![first submit rejected with Flag rejected. Case remains open.](assets/the-loom/07-rejected-base.png)

![second submit with the old _0f3251de suffix rejected](assets/the-loom/08-rejected-suffix.png)

## Challenge

> You found a fragment of an ancient loom's output - 320 rows of woven color, 6 hues, 180 threads wide.
>
> The weaver is gone. The fabric remains. Every thread remembers where it came from.
> The loom's rule was simple, local, and perfectly reversible. It never forgot.
> But the first row - the one that carried the message - has been torn away.
>
> The rest of the tapestry is still here. That is enough.
>
> Recover the hidden message.
>
> Flag format: 0xV01D{...}

Challenge data: `https://gofile.io/d/Q999qN9P`. Current handout: `loom_preview.png` (720×1280 RGB, 89,227 bytes, SHA-256 `fd9f58bd3c30b36b88e13fae0792a038b9935efeb7f20d0d91276f15e2c62e9c`). Every 4×4 block is one flat colour, so it is a 4× nearest-neighbour upscale of the 180×320 grid; sampling every 4th pixel gives the grid (180×320, SHA-256 `aec8826307308a1bc5c9866522fd5f26fdd9015e8f61450c6220e1a14dea6259`). The pre-update handout is still at the old r2.dev URL `loom.png` (180×320 RGB, 44,622 bytes, SHA-256 `cb3b228880fe8fb04e74cefa736137f75240f3e491797196457416ddc75de471`); it decodes to the accepted flag.

## Solution

**One pixel, one thread.** The preview has exactly six colours (rgb(10,10,30), (45,180,170), (90,220,120), (120,120,255), (180,60,120), (240,200,80)), about 9.5k pixels each, no anti-aliasing. Downscale 4× to the 180×320 grid: row `i` top to bottom, thread `x` left to right, value = hue index 0-5 in palette order. The first row was torn away, so grid row 0 is tapestry row 1 and the missing row sits one step above it.

![loom_preview.png: 4× upscale of the 320×180 grid, the torn row 0 on top, palette and zoom](assets/the-loom/02-tapestry.png)

**The rule is brickwork.** Reading row `i+1` from row `i` fails as a plain three-cell rule: the same `(left, centre, right)` triple produces different outputs in different places. Splitting the cells by the parity of `x+i` fixes it at once:

- `x+i` even: `row[i+1][x] = fe(row[i][x-1], row[i][x])`
- `x+i` odd: `row[i+1][x] = fo(row[i][x], row[i][x+1])`

`fe` and `fo` are 6×6 tables, and every one of their 36 input pairs occurs 735-866 times in the 319 surviving transitions, always with the same output. That is the whole loom: a brick wall of two-input rules, alternating every cell and every row.

![the learned rule: two cases on real pixels, the fe and fo tables, the pair map G](assets/the-loom/03-rule.png)

**Undoing one step.** Pair the cells `(j, j+1)` with `j+i` odd. Both cells of the pair read exactly the pair `(a, b) = (row[i][j], row[i][j+1])`:

```
row[i+1][j]   = fo(a, b)
row[i+1][j+1] = fe(a, b)
```

So every pair goes through the same map `G(a, b) = (fo(a, b), fe(a, b))`, and all 36 outputs are different, so `G` is a bijection. That is the "perfectly reversible" part: undo any row pair by pair. The torn row is at index −1, so `j + (−1)` odd means `j` even: pairs `(0,1), (2,3), …, (178,179)` of grid row 0, each through `G⁻¹`. Replaying the rule forward from the recovered row reproduces all 320 surviving rows pixel for pixel, which is the check that it is the right row.

**The message.** 180 threads = 60 base-6 triplets, `d0·36 + d1·6 + d2`, i.e. ASCII. The palette order is arbitrary, so the hue→digit labelling is unknown; the first seven characters of the flag are not. Of the 720 possible labellings, exactly one makes the first seven triplets read `0xV01D{`: hue 0→0, 1→1, 2→4, 3→5, 4→3, 5→2. With it, the first 43 triplets spell

```
0xV01D{th3_l00m_r3m3mb3rs_wh4t_t1m3_unw0v3}
```

and triplets 44-60 are random filler that decodes to junk under the same labelling.

![row 0 of the updated preview: 180 hues, the hue→digit mapping, 43 triplets → the new message, rejected by the platform](assets/the-loom/04-recovered.png)

The rule has to be learned from the surviving pixels, and the message row only exists after inverting the loom; a base-6 converter is the last step, not the solve.

### The accepted flag

The updated preview's message is not what the platform checks. The challenge record was re-released at 16:24 local on Dec 31 with the old id and no author; the new gofile preview was only uploaded at 16:37:28. The first blood, mast3rm1nds at 16:25:35, predates the new handout, so the flag at release was still the old message, with the dynamic tag removed. The pre-update handout `loom.png` (still served by the old r2.dev bucket) decodes to a 60-triplet row whose first 36 characters are the old key:

```
0xV01D{th3_l00m_r3m3mb3rs_th1s_d4wn}
```

That old recovered key is the accepted flag; the updated preview's `0xV01D{th3_l00m_r3m3mb3rs_wh4t_t1m3_unw0v3}` is a mismatch introduced when the handout was swapped without changing the base flag.

### The script

`solve.py` loads the 4× preview, checks that every 4×4 block is flat, downsamples to 180×320, learns `fe` and `fo` from the 319 transitions, builds `G`, inverts grid row 0, replays all 320 rows to prove the reconstruction, then tries all 720 labellings for the `0xV01D{` prefix and decodes the 60 triplets.

```python
import itertools
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "loom_preview.png")
W, H = 180, 320

im = Image.open(SRC).convert("RGB")
arr = np.array(im)
if arr.shape[:2] == (H * 4, W * 4):
    for dy in range(4):
        for dx in range(4):
            assert np.array_equal(arr[dy::4, dx::4], arr[::4, ::4])
    arr = arr[::4, ::4]
assert arr.shape[:2] == (H, W)
cols, inv = np.unique(arr.reshape(-1, 3), axis=0, return_inverse=True)
g = inv.reshape(H, W).astype(int)
assert len(cols) == 6
print(f"source {im.size[0]}x{im.size[1]} -> grid {W}x{H}, {len(cols)} hues")

fe, fo = {}, {}
for i in range(H - 1):
    for x in range(W):
        if (x + i) % 2 == 0:
            fe[(g[i, (x - 1) % W], g[i, x])] = int(g[i + 1, x])
        else:
            fo[(g[i, x], g[i, (x + 1) % W])] = int(g[i + 1, x])
assert len(fe) == len(fo) == 36
print(f"rule tables: fe {len(fe)}/36 pairs, fo {len(fo)}/36 pairs, both deterministic")

G = {k: (int(fo[k]), int(fe[k])) for k in fe}
Ginv = {v: k for k, v in G.items()}
assert len(Ginv) == 36
print(f"pair map G(a,b) = (fo, fe) is a bijection on 36 pairs: {len(Ginv) == 36}")

row0 = [0] * W
for x in range(0, W, 2):
    a, b = Ginv[(int(g[0, x]), int(g[0, x + 1]))]
    row0[x], row0[x + 1] = int(a), int(b)
print("recovered row 0:", "".join(map(str, row0)))

def step(row, t):
    out = [0] * W
    for x in range(W):
        if (x + t) % 2 == 0:
            out[x] = int(fe[(row[(x - 1) % W], row[x])])
        else:
            out[x] = int(fo[(row[x], row[(x + 1) % W])])
    return out

cur = row0[:]
ok = True
for i in range(H):
    cur = step(cur, i - 1)
    ok &= cur == list(g[i])
print(f"forward simulation of the recovered row reproduces all {H} rows: {ok}")
assert ok

digits = [int(c) for c in "".join(map(str, row0))]
pre = "0xV01D{"

def dec(perm, n):
    return "".join(
        chr(perm[digits[3 * k]] * 36 + perm[digits[3 * k + 1]] * 6 + perm[digits[3 * k + 2]])
        for k in range(n)
    )

for perm in itertools.permutations(range(6)):
    if dec(perm, len(pre)) == pre:
        break
print("hue -> digit from the 0xV01D{ prefix:", " ".join(f"{h}->{perm[h]}" for h in range(6)))

text = dec(perm, W // 3)
flag = text[text.index("0xV01D{"):text.index("}") + 1]
print("flag triplets:", len(flag), repr(flag))
print("remaining triplets: filler")
print("FLAG =", flag)
```

![solve.py with each block labelled](assets/the-loom/05-script.png)

![rendered transcript: solve.py downsamples the preview, learns the tables, recovers row 0, replays all 320 rows, prints the new message](assets/the-loom/06-solver.png)

The same solver on the pre-update 180×320 `loom.png` (the block check is skipped because there is no 4× upscale) prints the old key `0xV01D{th3_l00m_r3m3mb3rs_th1s_d4wn}`.

## Flag

The accepted flag is the pre-update recovered key:

```
0xV01D{th3_l00m_r3m3mb3rs_th1s_d4wn}
```

The updated preview decodes to `0xV01D{th3_l00m_r3m3mb3rs_wh4t_t1m3_unw0v3}`, which the platform rejected as submitted and with the old `_0f3251de` suffix. The new image's message is a mismatch: the platform record still accepts the old key, with the dynamic tag removed.
