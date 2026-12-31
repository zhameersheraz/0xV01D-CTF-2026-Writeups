# The Impossible Barcode

**Category:** Misc · **Points:** 84 · **Author:** Jinx - Yogesh Chalise · 208 solves

Six "damaged QR captures" that no scanner will read: every one is a version 5 QR with about two thirds of its modules erased. Five of them carry the same message under different masks, one is forged, and Reed-Solomon fills in what is missing.

## Challenge

> During the recovery of a corrupted optical archive, six damaged QR code captures were discovered. According to the technician's remaining notes, five of these captures contain the same confidential message, while one was deliberately forged.
>
> Each capture was recorded under different display settings, and portions of the original data have been permanently lost. Conventional QR scanners have failed to decode any of the surviving images.
>
> Your task is to identify the authentic fragments, reconstruct the original data and recover the hidden message.
>
> Not every black square carries the same meaning, and not every piece of evidence can be trusted.
>
> Flag format: 0xV01D{...}

Handout: `The_Impossible_Barcode-player.zip` (8,413 bytes, SHA-256 `3ec8e3d34dbf317f407edf0d8aa6589a9f4d0afa267d7aeca75be5bb3555c812`) with `README.txt` and `fragment_01.png` … `fragment_06.png`, 540×540 8-bit greyscale.

![the The Impossible Barcode challenge dialog](assets/the-impossible-barcode/01-challenge.png)

## Solution

**Grey is missing, not a colour.** Every capture is 540×540 with 12 px modules and a 4-module quiet zone: 45 modules a side, 37×37 of code, which is QR version 5. Each module is black, white or 128-grey, and the grey ones are erasures, not data. All 260 fixed function modules (finders, separators, timing, alignment, dark module) survive in every capture; only 182-208 of the 1079 data and error-correction modules do.

![the six captures: grey modules are erased, not a colour](assets/the-impossible-barcode/02-fragments.png)

**Stand them up first.** Finders, alignment pattern and timing lines give the turn: fragment 1 needs 90° clockwise, 2 needs 90° counter-clockwise then a mirror, 3 needs 180°, 4 a horizontal mirror, 5 is already upright and 6 needs 90° counter-clockwise. Two transforms pass the check on each fragment because the function layout is symmetric under transpose; the format bits and the data decide between the two later.

**The "display settings" are the QR masks.** Standing them up is not enough: the five authentic captures still disagree on most shared data modules, because each capture was written with a different mask pattern. The format information that names the mask is 97% gone (2 of 30 bits survive per fragment), so reading it is not an option. Trying all 8 masks on each fragment and comparing pairs on the modules they share does the job: for the right mask pair the agreement is 100% on every shared module, for any other pair it is coin-flip level.

![what each capture needed: turn, mask, verdict](assets/the-impossible-barcode/03-masks.png)

**Fragment 4 is the forgery.** The other five (1, 2, 3, 5, 6) agree on every overlap: 296 modules are shared by two or more of them and none conflicts. Their masks are 2, 7, 0, 5 and 3, and the 10 surviving format bits confirm EC level Q with exactly those masks. Fragment 4 (the mirrored one) agrees with nobody (best 73% over all turns and mask pairs, which is what 256 tries at a coin flip get you), so it is the forgery and goes in the bin.

![best agreement per fragment pair: the five agree 100%, fragment 4 sits at chance](assets/the-impossible-barcode/04-agreement.png)

**Merge, then let Reed-Solomon repair.** Unmasked, the five merge into one partial codeword stream: 656 of the 1079 data modules are known, 423 are missing. Version 5-Q has 4 Reed-Solomon blocks: two with 15 data bytes and two with 16, 18 check bytes each, 134 codewords interleaved. Each block's 18 parity checks (the codeword polynomial evaluated at α⁰…α¹⁷ over GF(256)) are 8 GF(2) equations on the module bits, so the erased modules are simply unknowns in a linear system: 576 equations, 416 unknown codeword bits, full rank, one solution. (The 7 remainder bits belong to no codeword and do not matter.)

With the gaps filled, all four blocks pass RS and the byte-mode segment (mode `0100`, length 37) reads:

```
Q5/7C9E1A|0xV01D{br0k3n_but_r34d4bl3}
```

The `Q5/7C9E1A` prefix before the bar is per-instance; the flag is the part after it. Rebuilding the 37×37 matrix from the codewords reproduces every surviving module of all five fragments (198/198, 182/182, 192/192, 208/208, 200/200) and zxing reads the rebuilt QR straight back.

![merged fragments, the rebuilt QR, and the decoded payload](assets/the-impossible-barcode/05-rebuild.png)

zxing reads none of the six raw captures, and CyberChef has no button for "four interleaved RS blocks with 40% of the bits erased". The solve is one script.

### The script

`solve.py` reads the six PNGs, keeps the transforms whose function modules match, links fragments that agree 100% under some turn and mask, merges the five, solves the RS parity checks as a GF(2) linear system, decodes the payload and rebuilds the QR.

```python
import itertools
import sys
from pathlib import Path

import numpy as np
from PIL import Image

N, MOD, QUIET = 37, 12, 4
LENS, EC = [15, 15, 16, 16], 18
FINDER = np.array([[int(max(abs(i - 3), abs(j - 3)) in (0, 1, 3)) for j in range(7)] for i in range(7)])
ALIGN = np.array([[int(max(abs(i - 2), abs(j - 2)) in (0, 2)) for j in range(5)] for i in range(5)])


def qr_layout():
    f = np.zeros((N, N), bool)
    v = np.full((N, N), -1, int)
    for r0, c0 in [(0, 0), (0, 30), (30, 0)]:
        f[r0:r0 + 7, c0:c0 + 7], v[r0:r0 + 7, c0:c0 + 7] = True, FINDER
    for k in range(8):
        for r, c in [(7, k), (k, 7), (7, 29 + k), (29 + k, 7), (29, k), (k, 29)]:
            f[r, c], v[r, c] = True, 0
    for k in range(8, 29):
        for r, c in [(6, k), (k, 6)]:
            f[r, c], v[r, c] = True, int(k % 2 == 0)
    f[28:33, 28:33], v[28:33, 28:33] = True, ALIGN
    f[29, 8], v[29, 8] = True, 1
    fmt = [(j, 8) for j in range(6)] + [(7, 8), (8, 8), (8, 7)] + [(8, 14 - j) for j in range(9, 15)]
    fmt += [(8, 36 - j) for j in range(8)] + [(22 + j, 8) for j in range(8, 15)]
    for r, c in fmt:
        f[r, c] = True
    return f, v, fmt


FUNC, EXPECT, FMT_POS = qr_layout()
DATA = ~FUNC


def mask_pattern(m):
    r, c = np.indices((N, N))
    return [((r + c) % 2 == 0), (r % 2 == 0), (c % 3 == 0), ((r + c) % 3 == 0),
            (((r // 2) + (c // 3)) % 2 == 0), ((r * c) % 2 + (r * c) % 3 == 0),
            (((r * c) % 2 + (r * c) % 3) % 2 == 0), (((r + c) % 2 + (r * c) % 3) % 2 == 0)][m]


MASKS = [mask_pattern(m) for m in range(8)]


def load_fragments(folder):
    idx = (QUIET + np.arange(N)) * MOD + MOD // 2
    out = {}
    for p in sorted(Path(folder).glob("fragment_*.png")):
        g = np.array(Image.open(p).convert("L"))[np.ix_(idx, idx)]
        out[int(p.stem[-2:])] = np.where(g == 128, -1, g == 0).astype(int)
    return out


def upright_candidates(g):
    out = []
    for k in range(4):
        for mirror in (False, True):
            t = np.fliplr(np.rot90(g, k)) if mirror else np.rot90(g, k)
            m = (t >= 0) & (EXPECT >= 0)
            if (t[m] == EXPECT[m]).all():
                name = ["", "rot90", "rot180", "rot270"][k] + ("+mirror" if mirror else "")
                out.append((name.lstrip("+") or "identity", t))
    return out


def unmask(b, m):
    return np.where(b >= 0, b ^ MASKS[m], -1)


def overlap(a, b):
    both = (a >= 0) & (b >= 0) & DATA
    return int((a[both] == b[both]).sum()), int(both.sum())


def agrees(a, b):
    eq, n = overlap(a, b)
    return eq == n > 0


def find_authentic(frags, cands):
    links, best = {i: [] for i in frags}, {}
    for i, j in itertools.combinations(sorted(frags), 2):
        top = (0, 0, None)
        for oi, (_, bi) in enumerate(cands[i]):
            for oj, (_, bj) in enumerate(cands[j]):
                for m1 in range(8):
                    for m2 in range(8):
                        eq, n = overlap(unmask(bi, m1), unmask(bj, m2))
                        if n and (not top[1] or eq * top[1] > top[0] * n):
                            top = (eq, n, (oi, oj, m1, m2))
        best[(i, j)] = top
        if top[0] == top[1]:
            links[i].append(j)
            links[j].append(i)
    authentic = sorted(i for i in frags if len(links[i]) == len(frags) - 2)
    return authentic, sorted(set(frags) - set(authentic)), best


def assignments(frags, cands, authentic):
    ref = authentic[0]
    for oi, (_, bref) in enumerate(cands[ref]):
        for mref in range(8):
            uref = unmask(bref, mref)
            choice = {ref: (oi, mref)}
            for j in authentic[1:]:
                hit = [(oj, m) for oj, (_, bj) in enumerate(cands[j]) for m in range(8)
                       if agrees(uref, unmask(bj, m))]
                if len(hit) != 1:
                    break
                choice[j] = hit[0]
            if len(choice) == len(authentic):
                merged = np.full((N, N), -1, int)
                for j, (oj, m) in choice.items():
                    u = unmask(cands[j][oj][1], m)
                    merged[(u >= 0) & DATA] = u[(u >= 0) & DATA]
                yield choice, merged


def placement_order():
    out = []
    col, up = N - 1, True
    while col > 0:
        col -= col == 6
        for r in (range(N - 1, -1, -1) if up else range(N)):
            for c in (col, col - 1):
                if not FUNC[r, c]:
                    out.append((r, c))
        col -= 2
        up = not up
    return out


ORDER = placement_order()


def to_blocks(seq):
    cw = [seq[8 * i:8 * i + 8] for i in range(134)]
    blocks = []
    for b in range(4):
        bits = []
        for k in range(LENS[b]):
            bits += cw[4 * k + b if k < 15 else 60 + (b - 2)]
        for k in range(EC):
            bits += cw[62 + 4 * k + b]
        blocks.append(bits)
    return blocks


EXP, LOG = [0] * 512, [0] * 256
x = 1
for i in range(255):
    EXP[i], LOG[x] = x, i
    x <<= 1
    x ^= 0x11D if x & 0x100 else 0
for i in range(255, 512):
    EXP[i] = EXP[i - 255]


def gmul(a, b):
    return 0 if a == 0 or b == 0 else EXP[LOG[a] + LOG[b]]


def solve_linear(rows, nvars):
    piv = {}
    for mask, rhs in rows:
        while mask:
            p = mask.bit_length() - 1
            if p not in piv:
                piv[p] = (mask, rhs)
                break
            pm, pr = piv[p]
            mask, rhs = mask ^ pm, rhs ^ pr
        else:
            if rhs:
                return None
    if len(piv) != nvars:
        return None
    sol = 0
    for p in sorted(piv):
        mask, rhs = piv[p]
        rest = mask ^ (1 << p)
        while rest:
            q = rest.bit_length() - 1
            rhs ^= (sol >> q) & 1
            rest ^= 1 << q
        sol |= rhs << p
    return sol


def repair(merged):
    blocks = to_blocks([int(merged[r, c]) for r, c in ORDER])
    var = {(b, p): i for i, (b, p) in enumerate((b, p) for b, bits in enumerate(blocks)
                                                 for p, v in enumerate(bits) if v < 0)}
    rows = []
    for b, bits in enumerate(blocks):
        n = len(bits) // 8
        for j in range(EC):
            coef = [EXP[(j * (n - 1 - i)) % 255] for i in range(n)]
            for q in range(8):
                mask = rhs = 0
                for i in range(n):
                    for t in range(8):
                        if not ((gmul(coef[i], 1 << (7 - t)) >> q) & 1):
                            continue
                        v = bits[8 * i + t]
                        if v < 0:
                            mask ^= 1 << var[(b, 8 * i + t)]
                        elif v:
                            rhs ^= 1
                rows.append((mask, rhs))
    sol = solve_linear(rows, len(var))
    if sol is None:
        return None
    full = [[0 if v < 0 else v for v in bits] for bits in blocks]
    for (b, p), i in var.items():
        full[b][p] = (sol >> i) & 1
    return full, len(var), len(rows)


def block_bytes(full):
    out = []
    for bits in full:
        vals = []
        for i in range(len(bits) // 8):
            byte = 0
            for t in range(8):
                byte = (byte << 1) | bits[i * 8 + t]
            vals.append(byte)
        out.append(vals)
    return out


def check_rs(full):
    for vals in block_bytes(full):
        for j in range(EC):
            acc = 0
            for i, v in enumerate(vals):
                acc ^= gmul(v, EXP[(j * (len(vals) - 1 - i)) % 255])
            if acc:
                return False
    return True


def decode(full):
    data = [byte for vals in block_bytes(full) for byte in vals[:len(vals) - EC]]
    bits = ''.join(f'{b:08b}' for b in data)
    count = int(bits[4:12], 2)
    return bits[:4], count, bytes(int(bits[12 + 8 * i:20 + 8 * i], 2) for i in range(count))


def format_word(mask):
    d = (0b11 << 3) | mask
    rem = d
    for _ in range(10):
        rem = (rem << 1) ^ ((rem >> 9) * 0x537)
    return ((d << 10) | rem) ^ 0x5412


def format_check(cands, choice):
    hit = tot = 0
    for i, (o, m) in choice.items():
        g = cands[i][o][1]
        w = format_word(m)
        for j, (r, c) in enumerate(FMT_POS):
            if g[r, c] >= 0:
                tot += 1
                hit += g[r, c] == (w >> (j % 15)) & 1
    return hit, tot


def rebuild(full, mask):
    cw = [[None] * 8 for _ in range(134)]
    for b in range(4):
        for k in range(LENS[b]):
            cw[4 * k + b if k < 15 else 60 + (b - 2)] = full[b][k * 8:k * 8 + 8]
        for k in range(EC):
            cw[62 + 4 * k + b] = full[b][(LENS[b] + k) * 8:(LENS[b] + k) * 8 + 8]
    stream = [bit for word in cw for bit in word] + [0] * 7
    mat = np.zeros((N, N), int)
    for (r, c), bit in zip(ORDER, stream):
        mat[r, c] = bit ^ (1 if MASKS[mask][r, c] else 0)
    mat[FUNC] = np.where(EXPECT[FUNC] >= 0, EXPECT[FUNC], 0)
    w = format_word(mask)
    for j, (r, c) in enumerate(FMT_POS):
        mat[r, c] = (w >> (j % 15)) & 1
    return mat


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else "extracted"
    frags = load_fragments(folder)
    cands = {i: upright_candidates(g) for i, g in frags.items()}
    print(f"fragments: {len(frags)} x {N}x{N} modules, {MOD} px each, {QUIET}-module quiet zone")
    print("upright candidates (finder/alignment/timing):")
    for half in (sorted(frags)[:3], sorted(frags)[3:]):
        print("  " + "   ".join(f"f{i} {'/'.join(nm for nm, _ in cands[i])}" for i in half))
    authentic, forged, best = find_authentic(frags, cands)
    print("best agreement over 8 masks, shared data modules:")
    pairs = [f"f{i}-f{j} {eq}/{n}" for (i, j), (eq, n, _) in best.items()
             if i in authentic and j in authentic]
    print("  " + "  ".join(pairs[:5]))
    print("  " + "  ".join(pairs[5:]))
    odd = [(eq / n, eq, n) for (i, j), (eq, n, _) in best.items() if i in forged or j in forged]
    lo, hi = min(odd), max(odd)
    print(f"  f4 vs the rest: {100 * lo[0]:.0f}-{100 * hi[0]:.0f}% "
          f"({lo[1]}/{lo[2]} .. {hi[1]}/{hi[2]}) -> forged: fragment {forged[0]}")
    for choice, merged in assignments(frags, cands, authentic):
        out = repair(merged)
        if out is None:
            continue
        full, nvars, neq = out
        parts = [f"f{i} {cands[i][o][0]} mask {m}" for i, (o, m) in choice.items()]
        print("chosen: " + " | ".join(parts[:3]))
        print("        " + " | ".join(parts[3:]))
        hit, tot = format_check(cands, choice)
        print(f"format bits: {hit}/{tot} surviving bits match EC level Q with these masks")
        known = sum(1 for r, c in ORDER if merged[r, c] >= 0)
        print(f"merged: {known} / {len(ORDER)} data modules known, {len(ORDER) - known} erased")
        print(f"blocks: RS(33,15)x2 + RS(34,16)x2, {EC} check bytes each")
        print(f"linear system: {nvars} unknown bits, {neq} equations -> unique solution")
        print("RS check:", "all 4 blocks ok" if check_rs(full) else "FAILED")
        mode, count, payload = decode(full)
        print(f"mode {mode} (byte), length {count}")
        print("payload:", payload.decode())
        mats = {i: rebuild(full, m) for i, (_, m) in choice.items()}
        good = 0
        for i in authentic:
            g = cands[i][choice[i][0]][1]
            cells = (g >= 0) & DATA
            good += int((g[cells] == mats[i][cells]).all())
        print(f"rebuilt QR: {good}/{len(authentic)} fragments match every surviving module")
        img = Image.fromarray(np.where(mats[authentic[0]].astype(bool), 0, 255).astype(np.uint8))
        img = img.resize((N * 10, N * 10), Image.NEAREST)
        img.save("rebuilt_qr.png")
        try:
            import zxingcpp
            print("zxing on rebuilt QR:", [r.text for r in zxingcpp.read_barcodes(img)])
        except ImportError:
            pass
        print("FLAG: 0xV01D{" + payload.decode().split("0xV01D{")[1])
        return


if __name__ == "__main__":
    main()
```

![solve.py part 1: layout, fragments, upright candidates, masks, the forgery](assets/the-impossible-barcode/06-script-1.png)

![solve.py part 2: blocks, GF(256), the linear system, the payload](assets/the-impossible-barcode/07-script-2.png)

![solve.py part 3: format bits, rebuild, main](assets/the-impossible-barcode/08-script-3.png)

Rendered transcript of the run:

![rendered transcript: solve.py output, ending in the flag](assets/the-impossible-barcode/09-solver.png)

## Flag

```
0xV01D{br0k3n_but_r34d4bl3}
```
