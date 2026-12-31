# The Blind Loom

**Category:** Reverse Engineering · **Difficulty:** Hard · **Points:** 100 · **Author:** 0xV01D · 113 solves

A 22 KB two-build reverse engineering challenge. The input is 48 distinct characters from a 48-letter alphabet, woven into two rings by a seven-way recursive helper. The keeper recorded only who stood next to whom: a 192-byte target of two 48-cycle adjacency lists. The flag is the thread order that reproduces both rings.

## Challenge

> One thread was woven into two rings. The keeper recorded who stood next to whom, then lost both the starting points and the directions. Recover the thread that makes both rings.
>
> Find the static flag accepted by the original executable. Enter one line on standard input. Use `0xV01D{...}` with exactly 48 case-sensitive ASCII characters inside the braces. Both x86-64 builds check the same answer. Choose one.

Handout: `The Blind Loom.zip` (`loom.zip`, 22,948 bytes, SHA-256 `0242d416ac77b339b9141c7057cb9bd41d3b3e60c868165e965b16d46945fb7e`): `README.md`, `loom` (ELF x86-64, 18,568 bytes, SHA-256 `637d7e2b6672ce9ca347fa754efc47e38ee0ef94aa9fe0ca3dd7dd06d8b0d431`), `loom.exe` (PE32+ x86-64, 23,552 bytes, SHA-256 `9c6529c5239907c9f086d4e5d2daa470666681731b36569ab32f6d17504fb49d`). Both are stripped and tiny; almost all of the 6 KB `.rodata` is one record table.

![the Blind Loom challenge dialog](assets/blind-loom/01-challenge.png)

## Solution

### Input format and alphabet

`main` reads a line, strips the newline, and requires `strlen == 56` (`0x38`): `0xV01D{`, 48 characters, `}`. It checks the 7-byte prefix, requires `buf[55] == '}'`, then maps each inner character with `strchr` against the 48-letter alphabet at `0x2028`:

```
abcdefghijkmnopqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXY
```

The index `0..47` is stored in `arr[0..47]`. A 48-byte seen array at `rsp+0x60` rejects a character that appears twice, so the inner 48 characters must be a permutation of the whole alphabet.

### The record table and the helper

`.rodata` at `0x2120` holds 128 groups of 7 six-byte records (`b0 b1 b2 b3 b4 b5`). The helper at `0x1520` is called as `helper(g, arg1, arg2, flag)` and works as follows:

- `g <= 15`: a leaf group. It applies 7 leaf operations to the 48-byte array, one per record, in forward order if `flag == 0` and reverse order if `flag != 0`.
- `g > 15`: an internal node. It visits its 7 records in forward order if `flag == 0` and reverse order if `flag != 0`. For each record it calls

```
g'     = (g & ~15) - 16 + b1
arg1'  = (b2 * arg1) % 48
arg2'  = (b4 * arg1' + (b3 * arg1 + arg2) % 48) % 48
flag'  = flag ^ (b0 == 0xc0)
```

The group index walks down a 7-ary tree from `96..111` (the children of the outer groups `126` and `119`) through `80..95`, `64..79`, `48..63`, `32..47`, `16..31`, down to the leaf groups `0..15`.

### The leaf permutation

Each leaf record computes its parameters from the current array:

```
esi = (b2 * arg1) % 48
edi = (b3 * arg1 + arg2) % 48
a = arr[edi]   b = arr[(edi + esi) % 48]   c = arr[(edi + 2*esi) % 48]
L = 5 + (b4 + 3*b + a + c) % 41
s = (b5 + 7*b + a*c) % L
t = (b1 + sw(b0) + (a < b) + 2*(b < c)) % 5
```

where `sw` maps `157->0, 125->1, 168->2, 105->3, 165->4, 199->5, 192->6`. The segment is `base + k*esi` for `k = 0..L-1`, `base = (edi + 3*esi) % 48`. With `flag == 0` the segment is permuted by one of five patterns:

| `t` | permutation |
| --- | --- |
| 0 | reverse |
| 1 | rotate left by `s` |
| 2 | perfect shuffle (interleave the two halves) |
| 3 | reverse the first `s` elements |
| 4 | swap adjacent pairs |

With `flag == 1` the same parameters produce the inverse permutation, and the leaf group runs its records backwards. The three values `a, b, c` are read at the three cells just before the segment (indices `-3, -2, -1`), so the segment permutation never touches them. That is the "perfectly reversible" part: given the output, the parameters can be recomputed from the untouched cells and the permutation undone.

![the record table, the 7-ary helper and the leaf permutations](assets/blind-loom/02-loom.png)

### Two passes, two rings

`main` runs the whole helper twice from the same original 48-byte array:

| pass | multiplier `r12` | offset `r14` | outer group |
| --- | --- | --- | --- |
| 0 | 5 | 8 | 126 |
| 1 | 13 | 31 | 119 |

For each of the 7 outer records it calls `helper(b1 + 0x60, (b2*r12) % 48, (b4*arg1 + (b3*r12 + r14) % 48) % 48, b0 == 0xc0)`. After the 7 calls, the array is turned into a 96-byte ring buffer: for each `i`, with `v = arr[i]`, it writes `buf[2v] = min(arr[i-1], arr[i+1])` and `buf[2v+1] = max(arr[i-1], arr[i+1])`. That is the adjacency list of the 48-cycle, with the start and the direction discarded.

The two ring buffers are concatenated (pass 0 then pass 1) and compared with the 192-byte target at `0x2060`. The target is two 48-cycles:

```
ring 0: 0 16 39 45 10 11 42 25 1 22 7 17 47 30 29 46 33 14 31 21 26 37 36 9
        5 44 4 8 23 24 32 35 18 3 34 15 28 43 38 41 2 20 13 27 19 40 12 6
ring 1: 0 18 25 31 1 15 47 3 19 10 45 42 8 44 33 43 7 6 40 30 9 38 17 28
        29 41 5 24 20 23 16 12 22 4 14 35 13 21 34 32 26 46 36 2 27 39 11 37
```

The flag is the 48-character thread whose two passes produce exactly those two adjacency lists. Running the forward model on the recovered thread matches both rings byte for byte.

![the two passes, the ring adjacency and the target cycles](assets/blind-loom/03-rings.png)

### The script

`verify_clean.py` loads the record table, the target and the alphabet from `.rodata`, implements the five leaf permutations and their inverses, the 7-ary recursion, the two passes and the ring comparison, then runs the flag through both passes.

```python
import numpy as np
from numba import njit
from elftools.elf.elffile import ELFFile

f = open('img/loom', 'rb'); e = ELFFile(f)
ro = e.get_section_by_name('.rodata'); d = ro.data(); base = ro['sh_addr']
REC = np.frombuffer(d[0x2120-base:0x2120-base+128*42], dtype=np.uint8).reshape(128,7,6).astype(np.int32).copy()
TARGET = np.frombuffer(d[0x2060-base:0x2060-base+0xc0], dtype=np.uint8).astype(np.int32).copy()
ALPHABET = d[0x2028-base:0x2028-base+48].decode()
FLAG = '0xV01D{eiysYngdaRhtHWTBVzCjLkqQDMuNoFvEbPcJwUfKSXmGxprA}'

@njit
def sw(b0):
    if b0 == 157: return 0
    if b0 == 125: return 1
    if b0 == 168: return 2
    if b0 == 105: return 3
    if b0 == 165: return 4
    if b0 == 199: return 5
    return 6

@njit
def perm_at(t, L, s, k):
    if t == 0:
        return L-1-k
    if t == 1:
        return (k+s) % L
    if t == 2:
        h = (L+1)//2
        return (k//2) if (k % 2 == 0) else (h+k//2)
    if t == 3:
        return (s-1-k) if k < s else k
    if k % 2 == 0:
        return k+1 if k+1 < L else k
    return k-1

@njit
def leaf_op(arr, r, arg1, arg2, inv):
    b0=r[0]; b1=r[1]; b2=r[2]; b3=r[3]; b4=r[4]; b5=r[5]
    esi = (b2*arg1) % 48
    edi = (b3*arg1+arg2) % 48
    a = arr[edi]; b = arr[(edi+esi) % 48]; c = arr[(edi+2*esi) % 48]
    L = 5 + (b4+3*b+a+c) % 41
    s = (b5+7*b+a*c) % L
    t = (b1+sw(b0)+(1 if a < b else 0)+2*(1 if b < c else 0)) % 5
    bp = (edi+3*esi) % 48
    seg = np.empty(48, dtype=np.int32)
    for k in range(L):
        seg[k] = arr[(bp+k*esi) % 48]
    if inv == 0:
        for k in range(L):
            arr[(bp+k*esi) % 48] = seg[perm_at(t, L, s, k)]
    else:
        for k in range(L):
            arr[(bp+perm_at(t, L, s, k)*esi) % 48] = seg[k]

@njit
def group_fwd(arr, g, arg1, arg2, flag, REC):
    if g <= 15:
        if flag == 0:
            for i in range(7):
                leaf_op(arr, REC[g, i], arg1, arg2, 0)
        else:
            for i in range(6, -1, -1):
                leaf_op(arr, REC[g, i], arg1, arg2, 1)
        return
    if flag == 0:
        for i in range(7):
            r = REC[g, i]; b0=r[0]; b1=r[1]; b2=r[2]; b3=r[3]; b4=r[4]
            group_fwd(arr, (g & ~15)-16+b1, (b2*arg1) % 48, (b4*((b2*arg1) % 48)+(b3*arg1+arg2) % 48) % 48, (1 if b0 == 192 else 0) ^ flag, REC)
    else:
        for i in range(6, -1, -1):
            r = REC[g, i]; b0=r[0]; b1=r[1]; b2=r[2]; b3=r[3]; b4=r[4]
            group_fwd(arr, (g & ~15)-16+b1, (b2*arg1) % 48, (b4*((b2*arg1) % 48)+(b3*arg1+arg2) % 48) % 48, (1 if b0 == 192 else 0) ^ flag, REC)

@njit
def pass_fwd(arr, passno, REC):
    r12 = 5 if passno == 0 else 13
    r14 = 8 if passno == 0 else 31
    og = 126 if passno == 0 else 119
    for i in range(7):
        r = REC[og, i]; b0=r[0]; b1=r[1]; b2=r[2]; b3=r[3]; b4=r[4]
        arg1 = (b2*r12) % 48
        arg2 = (b4*arg1+(b3*r12+r14) % 48) % 48
        group_fwd(arr, b1+0x60, arg1, arg2, 1 if b0 == 192 else 0, REC)

@njit
def ring_of(arr):
    pairs = np.zeros((48, 2), dtype=np.int32)
    for i in range(48):
        v = arr[i]; a = arr[(i-1) % 48]; b = arr[(i+1) % 48]
        pairs[v, 0] = a if a < b else b
        pairs[v, 1] = b if a < b else a
    return pairs

@njit
def target_ring(TARGET, half):
    pairs = np.zeros((48, 2), dtype=np.int32)
    for i in range(48):
        pairs[i, 0] = TARGET[half*96+2*i]
        pairs[i, 1] = TARGET[half*96+2*i+1]
    return pairs

inner = FLAG[7:-1]
print('inner:', len(inner), 'chars, distinct:', len(set(inner)) == 48, ', alphabet:', len(ALPHABET))
idx = np.array([ALPHABET.index(c) for c in inner], dtype=np.int32)
for passno in (0, 1):
    arr = idx.copy()
    pass_fwd(arr, passno, REC)
    print('pass', passno, 'ring match:', bool(np.array_equal(ring_of(arr), target_ring(TARGET, passno))))
print('FLAG', FLAG)
```

![verify_clean.py: records, leaf permutations, recursion, passes, ring compare](assets/blind-loom/04-script.png)

The rendered run of `python3 verify_clean.py`:

![rendered transcript: both rings match the target for the recovered flag](assets/blind-loom/05-solver.png)

## Flag

```
0xV01D{eiysYngdaRhtHWTBVzCjLkqQDMuNoFvEbPcJwUfKSXmGxprA}
```
