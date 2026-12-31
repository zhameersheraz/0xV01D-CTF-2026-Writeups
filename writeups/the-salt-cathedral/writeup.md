# The Salt Cathedral

**Category:** Crypto · **Difficulty:** Hard · **Points:** 326 · **Author:** 3xMB · 116 solves

Five sealed stages in one handout, same `vault.py` harness as Passenger 625. Pose eight surveyor frames from overlapping marks, run a quorum over signed slips, interpolate three watermarks per lane over GF(65537), read a 3-uniform morphism of depth 137 through 4×4 matrices, and sum 16! assignments by inversion count mod 4.

## Challenge

> Rain took the roof first. The sea took the rest.
> Inside the flooded nave, eight surveyors marked the same stones.
> Glass beneath the water gave them a second congregation.
> Half the statues raised the wrong hand.
> The mason accepted only what he could turn into place.
>
> All tools and resources are allowed, including Linux utilities, custom scripts and AI assistants. The challenge runs locally. Every team receives the same files.
>
> Flag format `0xV01D{...}`
>
> Attachment `The-Salt-Cathedral.zip`

Handout: `START_HERE.md`, `vault.py`, `requirements.txt`, `01/{FIELD.md, choir.json, next.vlt}`. Each answer is raw bytes written to a file and fed to `python vault.py NN NN.bin`; the AEAD key is HKDF over the answer bytes with the JSON header as `info` prefix and AAD.

![The Salt Cathedral challenge dialog](assets/salt/01-challenge.png)

## Solution

### Stage 1: Soundings

`choir.json` has `overlap: 12` and eight stalls of 40 integer triples each. Stall 0 is the world; every other stall sits at `world = R p + t` with `R` a signed permutation of the axes. "All builders were right-handed" means `det(R) = +1`: only the 24 proper cube rotations count.

For each ordered stall pair and each proper rotation, count the anchor differences `a - R b` over all point pairs; any shift occurring ≥ 12 times is a certified join. The result is a clean structure: the proper joins form the cycle `0-1-2-3-4-5-6-7-0` with **13** shared marks each, and propagate consistently to all eight stalls. The 24 improper rotations produce four more joins (`0-4, 1-5, 2-6, 3-7` with **12** shared marks each), the looking-glass echoes; they fit no right-handed pose chain and are dropped.

![the eight stalls: proper joins in green, mirror echoes dashed, poses on the right](assets/salt/02-stalls.png)

Poses are written in stall order: nine signed bytes for `R` row-major, then three signed 32-bit big-endian integers for `t`: 21 bytes per stall, **168 bytes**. `vault.py 01` opens `02`.

```python
import itertools
import json
import struct
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).parent
BASE = HERE / "The-Salt-Cathedral"
data = json.loads((BASE / "01/choir.json").read_text())
echoes = [list(map(tuple, s)) for s in data["echoes"]]
overlap = data["overlap"]
n = len(echoes)
IDENT = ((1, 0, 0), (0, 1, 0), (0, 0, 1))


def matmul(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def matvec(m, v):
    return tuple(sum(m[i][k] * v[k] for k in range(3)) for i in range(3))


def det(m):
    return (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
            - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
            + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))


mats = []
for perm in itertools.permutations(range(3)):
    for signs in itertools.product((1, -1), repeat=3):
        m = [[0] * 3 for _ in range(3)]
        for r, c in enumerate(perm):
            m[r][c] = signs[r]
        m = tuple(tuple(r) for r in m)
        mats.append((m, det(m)))

edges = defaultdict(list)
for i in range(n):
    for j in range(n):
        if i == j:
            continue
        for m, d in mats:
            if d != 1:
                continue
            moved = [matvec(m, p) for p in echoes[j]]
            shifts = Counter((a[0] - b[0], a[1] - b[1], a[2] - b[2]) for a in echoes[i] for b in moved)
            for t, c in shifts.items():
                if c >= overlap:
                    edges[(i, j)].append((m, t, c))

pose = {0: (IDENT, (0, 0, 0))}
while len(pose) < n:
    for (i, j), options in edges.items():
        if i in pose and j not in pose:
            ri, ti = pose[i]
            for m, t, c in options:
                pose[j] = (matmul(ri, m), tuple(a + b for a, b in zip(matvec(ri, t), ti)))

out = bytearray()
for stall in range(n):
    r, t = pose[stall]
    out += struct.pack("9b", *[v for row in r for v in row])
    out += struct.pack(">3i", *t)
(HERE / "01.bin").write_bytes(out)
print(f"stalls: {n}  joins (det +1): {len(edges)}  bytes: {len(out)}")
for stall in range(n):
    r, t = pose[stall]
    print(stall, "R", [v for row in r for v in row], "t", t)
```

![stage1.py with each block labelled](assets/salt/08-script-1.png)

### Stage 2: A quorum below the waterline

`02/ballots.json` holds eight raw Ed25519 public keys (one per stall) and 272 slips `[stall, body hex, signature hex]`. A slip is valid when its 64-byte signature verifies over `SALT/1 + 0x00 + body` under the stall's key; 240 are valid and 32 are forged. The first 12 bytes of a 48-byte body are the world `x, y, z` as signed int32 big-endian.

Carrying the stage 1 poses forward, the eight stalls' 320 marks collapse to **216 world places**: 144 seen by one stall, 40 by two, and **32 seen by three stalls**, the only qualified places.

![the quorum: 32 qualified places, and the six slips filed at one of them](assets/salt/03-quorum.png)

Each qualified place has two bodies in the pile. The genuine body carries two valid signatures from two of its three witnesses: accepted. The decoy carries one witness signature, one valid signature from a stall that never saw the place (not a qualified signer), and one forged signature: rejected. One duplicate slip repeats a witness vote and is ignored. The 40 two-witness places have bodies signed by both of their witnesses, but the place itself is not qualified. Exactly **32 bodies** are accepted; sorted by signed coordinate triple they become **1536 bytes** and open `03`.

```python
import json
import struct
from collections import Counter, defaultdict
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

HERE = Path(__file__).parent
BASE = HERE / "The-Salt-Cathedral"

choir = json.loads((BASE / "01/choir.json").read_text())
echoes = [list(map(tuple, s)) for s in choir["echoes"]]
pose_bytes = (HERE / "01.bin").read_bytes()
poses = []
for i in range(len(echoes)):
    chunk = pose_bytes[i * 21:(i + 1) * 21]
    r = struct.unpack("9b", chunk[:9])
    r = (r[0:3], r[3:6], r[6:9])
    t = struct.unpack(">3i", chunk[9:])
    poses.append((r, t))

saw = defaultdict(set)
for stall, (r, t) in enumerate(poses):
    for p in echoes[stall]:
        w = tuple(r[i][0] * p[0] + r[i][1] * p[1] + r[i][2] * p[2] + t[i] for i in range(3))
        saw[w].add(stall)
qualified = {w for w, s in saw.items() if len(s) >= 3}

ballots = json.loads((BASE / "02/ballots.json").read_text())
public = [Ed25519PublicKey.from_public_bytes(bytes.fromhex(h)) for h in ballots["public"]]

bodies = defaultdict(set)
bad = 0
for stall, body_hex, sig_hex in ballots["slips"]:
    body = bytes.fromhex(body_hex)
    try:
        public[stall].verify(bytes.fromhex(sig_hex), b"SALT/1\x00" + body)
    except InvalidSignature:
        bad += 1
        continue
    coord = struct.unpack(">3i", body[:12])
    if coord in qualified and stall in saw[coord]:
        bodies[body].add(stall)

accepted = [b for b, signers in bodies.items() if len(signers) >= 2]
accepted.sort(key=lambda b: struct.unpack(">3i", b[:12]))
out = b"".join(accepted)
(HERE / "02.bin").write_bytes(out)
print(f"places: {len(saw)}  qualified (>=3 stalls): {len(qualified)}")
print(f"slips: {len(ballots['slips'])}  bad signatures: {bad}  accepted bodies: {len(accepted)}  bytes: {len(out)}")
for b in accepted[:4]:
    print(" ", struct.unpack(">3i", b[:12]), b[:12].hex())
```

![stage2.py with each block labelled](assets/salt/09-script-2.png)

### Stage 3: The three watermarks

Pair the 32 accepted bodies, in order, with the 32 abscissae in `depths.json`. Discard the 12 coordinate bytes; the remaining 36 bytes are twelve unsigned 3-byte big-endian integers read as `k = 0` lanes 0..3, `k = 1` lanes 0..3, `k = 2` lanes 0..3.

Each lane holds an independent polynomial `F` of degree below 96 over GF(65537), and the measurement at `k` is the coefficient of `Z^k` in `F(x + Z)`:

`measurement_k(x) = sum_{d>=k} C(d,k) x^(d-k) c_d  (mod 65537)`

32 abscissae × 3 values = 96 equations for the 96 coefficients of a lane: a square 96×96 system, solved by Gaussian elimination mod 65537 for each of the four lanes and re-checked against every measurement. The 384 residues (degree ascending, lanes 0..3 inside each degree, 3 bytes big-endian each) are **1152 bytes** and open `04`.

![body layout, the Z-coefficient identity and the recovered coefficients](assets/salt/04-watermarks.png)

```python
import json
from pathlib import Path

HERE = Path(__file__).parent
BASE = HERE / "The-Salt-Cathedral"
P = 65537
DEG = 96

blob = (HERE / "02.bin").read_bytes()
bodies = [blob[i:i + 48] for i in range(0, len(blob), 48)]
xs = json.loads((BASE / "03/depths.json").read_text())["abscissae"]
assert len(bodies) == len(xs) == 32

measures = []
for body in bodies:
    measures.append([int.from_bytes(body[12 + 3 * j:15 + 3 * j], "big") for j in range(12)])


def binom(n, k):
    if k < 0 or k > n:
        return 0
    r = 1
    for i in range(k):
        r = r * (n - i) // (i + 1)
    return r


def solve(matrix, rhs, p):
    n = len(matrix)
    a = [row[:] + [rhs[i] % p] for i, row in enumerate(matrix)]
    for col in range(n):
        piv = next(r for r in range(col, n) if a[r][col] % p)
        a[col], a[piv] = a[piv], a[col]
        inv = pow(a[col][col], p - 2, p)
        a[col] = [v * inv % p for v in a[col]]
        for r in range(n):
            if r != col and a[r][col]:
                f = a[r][col]
                a[r] = [(a[r][j] - f * a[col][j]) % p for j in range(n + 1)]
    return [a[i][n] % p for i in range(n)]


coeffs = [[0] * DEG for _ in range(4)]
for lane in range(4):
    mat = []
    rhs = []
    for i, x in enumerate(xs):
        for k in range(3):
            row = [0] * DEG
            for d in range(k, DEG):
                row[d] = binom(d, k) * pow(x, d - k, P) % P
            mat.append(row)
            rhs.append(measures[i][k * 4 + lane])
    sol = solve(mat, rhs, P)
    for i, x in enumerate(xs):
        for k in range(3):
            got = sum(sol[d] * binom(d, k) * pow(x, d - k, P) for d in range(k, DEG)) % P
            assert got == measures[i][k * 4 + lane]
    coeffs[lane] = sol
    print(f"lane {lane}: solved, c0..c2 = {sol[:3]}")

out = bytearray()
for d in range(DEG):
    for lane in range(4):
        out += coeffs[lane][d].to_bytes(3, "big")
(HERE / "03.bin").write_bytes(out)
print(f"coefficients: {DEG} x 4 = {DEG * 4} residues, {len(out)} bytes")
```

![stage3.py with each block labelled](assets/salt/10-script-3.png)

### Stage 4: One hundred and thirty-seven tides

Read the 384 residues as 24 consecutive row-major 4×4 matrices over GF(65537): matrix `4*s + phase` belongs to symbol `s` (0..5) at phase 0..3. `tide.json` gives the 3-uniform rewrite (six symbols → three children), the phase shift table, root 4, depth 137, and a half-open interval `[start, end)` of the expanded word, a window of about 1.83×10^65 symbols inside a 3^137-letter word, so it can only be handled symbolically.

A block is summarised for each starting phase `p` by its end phase `e[p]` and its matrix product `P[p]` (accumulator is left-multiplied: `acc <- M * acc`). Two blocks compose as `e = eB[eA[p]]`, `P = PB[eA[p]] * PA[p]`. `full(s, d)` composes the three children of `s` at depth `d-1`; `span(s, d, lo, hi)` walks only the children overlapping the requested range. Starting at the supplied phase 0, the retained interval ends at **phase 2** with a definite 4×4 matrix.

![the morphism, the block summary rule, and the final matrix](assets/salt/05-tides.png)

The answer is one phase byte followed by the matrix row-major, three big-endian bytes per residue: **49 bytes**, opening `05`. The block algebra was cross-checked against a direct letter-by-letter expansion at depth 5.

```python
import json
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).parent
BASE = HERE / "The-Salt-Cathedral"
P = 65537

blob = (HERE / "03.bin").read_bytes()
residues = [int.from_bytes(blob[3 * i:3 * i + 3], "big") for i in range(384)]
mats = []
for j in range(24):
    v = residues[16 * j:16 * j + 16]
    mats.append([[v[4 * r + c] for c in range(4)] for r in range(4)])

tide = json.loads((BASE / "04/tide.json").read_text())
rewrite, shift = tide["rewrite"], tide["shift"]
root, phase0, depth = tide["root"], tide["phase"], tide["depth"]
start, end = int(tide["start"]), int(tide["end"])
IDENT = [[1 if i == j else 0 for j in range(4)] for i in range(4)]


def mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) % P for j in range(4)] for i in range(4)]


def compose(first, second):
    e1, p1 = first
    e2, p2 = second
    return (tuple(e2[e1[p]] for p in range(4)), [mul(p2[e1[p]], p1[p]) for p in range(4)])


IDENTITY_BLOCK = ((0, 1, 2, 3), [IDENT, IDENT, IDENT, IDENT])
pow3 = [1] * (depth + 1)
for i in range(1, depth + 1):
    pow3[i] = pow3[i - 1] * 3


@lru_cache(maxsize=None)
def full(s, d):
    if d == 0:
        return (tuple(shift[s][p] for p in range(4)), [mats[4 * s + p] for p in range(4)])
    acc = IDENTITY_BLOCK
    for child in rewrite[s]:
        acc = compose(acc, full(child, d - 1))
    return acc


def span(s, d, lo, hi):
    if lo == 0 and hi == pow3[d]:
        return full(s, d)
    size = pow3[d - 1]
    acc = IDENTITY_BLOCK
    for idx, child in enumerate(rewrite[s]):
        a = idx * size
        left, right = max(lo, a), min(hi, a + size)
        if left < right:
            acc = compose(acc, span(child, d - 1, left - a, right - a))
    return acc


ends, prods = span(root, depth, start, end)
acc = prods[phase0]
final_phase = ends[phase0]
out = bytes([final_phase]) + b"".join(v.to_bytes(3, "big") for row in acc for v in row)
(HERE / "04.bin").write_bytes(out)
print(f"interval length: {end - start}")
print(f"final phase: {final_phase}  bytes: {len(out)}")
print("matrix rows:", acc)
```

![stage4.py with each block labelled](assets/salt/11-script-4.png)

### Stage 5: Who heard the last bell?

`05/bells.json` gives 16 raw X25519 private keys (listeners) and 16 raw X25519 public keys (bells). With `T` the 49-byte stage-4 answer:

`S_ij = X25519(priv_i, pub_j)`
`w[i][j] = int(SHA256("BELL" + 0x00 + T + byte(i) + byte(j) + S_ij)) mod (2^61 - 1)`

Every bijection `pi` of bells to listeners contributes `prod_i w[i][pi(i)]` to ledger `inv(pi) mod 4`, where `inv` counts pairs `i < j` with `pi(i) > pi(j)`. 16! is about 2×10^13, so the sum is done by DP over subsets: state `(mask, inv mod 4)`, assigning listener `i = popcount(mask)` to an unused bell `j` adds `#{used bells > j}` inversions and multiplies by `w[i][j]`. 65536 × 4 states.

![the weight rule, the subset DP, the four ledgers and two independent checks](assets/salt/06-bells.png)

Two checks confirm the result: the sum of the four ledgers equals the permanent of `W` (computed by an independent subset DP without inversion tracking), and `L0 + L2 - L1 - L3` equals `det(W)` mod 2^61−1 (the signed sum over permutations is the determinant); both match. The four ledgers as unsigned 64-bit big-endian words are **32 bytes**; `vault.py 05` opens `finish/flag.txt`.

```python
import hashlib
import json
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey

HERE = Path(__file__).parent
BASE = HERE / "The-Salt-Cathedral"
P = (1 << 61) - 1

T = (HERE / "04.bin").read_bytes()
data = json.loads((BASE / "05/bells.json").read_text())
privs = [X25519PrivateKey.from_private_bytes(bytes.fromhex(h)) for h in data["listeners"]]
pubs = [X25519PublicKey.from_public_bytes(bytes.fromhex(h)) for h in data["bells"]]
n = len(privs)
assert len(pubs) == n

w = [[0] * n for _ in range(n)]
for i in range(n):
    for j in range(n):
        shared = privs[i].exchange(pubs[j])
        digest = hashlib.sha256(b"BELL\x00" + T + bytes([i]) + bytes([j]) + shared).digest()
        w[i][j] = int.from_bytes(digest, "big") % P

size = 1 << n
dp = [[0, 0, 0, 0] for _ in range(size)]
dp[0][0] = 1
for mask in range(size):
    row = dp[mask]
    if not any(row):
        continue
    i = bin(mask).count("1")
    if i == n:
        continue
    for j in range(n):
        if mask >> j & 1:
            continue
        added = bin(mask >> (j + 1)).count("1")
        nxt = dp[mask | (1 << j)]
        wij = w[i][j]
        for r in range(4):
            if row[r]:
                nr = (r + added) % 4
                nxt[nr] = (nxt[nr] + row[r] * wij) % P

ledgers = dp[size - 1]
out = b"".join(v.to_bytes(8, "big") for v in ledgers)
(HERE / "05.bin").write_bytes(out)
print(f"listeners: {n}  bells: {n}  permutations: {n}!  bytes: {len(out)}")
print("ledgers:", ledgers)
```

![stage5.py with each block labelled](assets/salt/12-script-5.png)

### The five seals in one run

Each stage script writes its raw answer bytes and `vault.py` opens the next seal, interleaved so every stage's evidence exists before it is read.

![rendered transcript: the five seals opening in order](assets/salt/07-vault.png)

## Flag

```
0xV01D{the_bells_below_the_tide_3ff04ea03de2a0ec5690cb55}
```
