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
