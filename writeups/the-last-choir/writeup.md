# The Last Choir

**Category:** Reverse Engineering · **Points:** 100 · **Author:** 0xV01D · 121 solves

A 174 KB ELF (and a 177 KB PE) that turns 79 characters from an 8-letter alphabet into 79 seats, removes them one by one with a closing-up array, and judges the order with a 79-block table lookup. Each removal becomes a node of a full binary tree of 79 nodes; every node contributes one lookup in postorder, and the last voice must be 19. A target-directed tree search recovers the seating order in about a minute.

## Challenge

> There are 79 seats. Each singer leaves an empty space that immediately closes up. A voice can change the cue for someone still waiting backstage. Recover the original seating order that the conductor accepts.
>
> Find the static flag accepted by the original executable. Enter one line on standard input. Use `0xV01D{...}` with exactly 79 case-sensitive ASCII characters inside the braces. Both x86-64 builds check the same answer. Choose one.

Handout: `The Last Choir.zip` (`choir.zip`, 79,974 bytes, SHA-256 `3079439d37b20a9aac662040bbaf9dc19c88a952d21bf032408a77c1d02501a4`): `README.md`, `choir` (ELF x86-64, 174,216 bytes, SHA-256 `c566c25f64b2df6451dea165dcd799ebfcec965743138fbaea3fdfada97196fc`), `choir.exe` (PE32+ x86-64, 177,152 bytes, SHA-256 `df25e64cc71037b6956c6016dc38cff3e8981f5c6a241bd5a8431785cd6ff2d1`). Both are stripped and built from the same source; the Linux build is the one analysed here.

![the Last Choir challenge dialog](assets/the-last-choir/01-challenge.png)

## Solution

### Input and alphabet

`main` reads a line and requires `strlen == 87` (`0x57`): `0xV01D{`, 79 characters, `}`. It checks the 7-byte prefix and `buf[86] == '}'`, then maps each inner character with `strchr` against the 8-letter alphabet at `0x2021`:

```
J7pQ3nWt
```

The result is 79 values in `0..7` at `arr[0..78]`. Every inner character must be one of those eight letters.

### The stack machine

The `.rodata` table at `0x2040` is 79 blocks of 2048 bytes, values `1..64`, with about 226 non-zero entries per block. The program keeps a stack of 20-byte entries `(f0, f1, f2, f3, type)`, starts with `[5,0,0,0,0]`, and tracks `sp` (stack index), `r14` (removed seats), `r13` (table block), `r12` (current voice) and `r10` (zero-lookup flag).

**Type 0, remove a seat.** With `f0` the current cue:

```
idx = (11*f0 + 7*r14) % (79 - r14)
v = arr.pop(idx)                  // memmove closes the gap
r8 = (v + 0xa0 - f0 - r14) % 8
f1 = r14, f2 = r8 % 4, f3 = 0
```

If `r8 <= 3` the seat is a leaf and its table lookup happens immediately, with `r12` forced to 0. If `r8 >= 4`, the program rejects when `sp == 12`, pushes a child at `sp+1` with `f0 = (3*f0 + 5*f2 + r14 + sp) % 8`, and marks the current entry `type = 1`.

**Type 1, second child.** It stores `f3 = r12`, sets `type = 2`, and pushes a child with `f0 = (3*f2 + f0 + r12 + r13) % 8`.

**Type 2, lookup and pop.** The lookup index is

```
val = (f1*73 + sp*91 + f0*357 + f2*491 + f3*27 + r12*f3*6 + r12*41) & 0x7ff
t = table[r13*2048 + val]
```

If `t == 0`, the flag `r10` is set and `r12 = (val % 64) + 1`; otherwise `r12 = t`. Then `r13 += 1` and the entry is popped. When the stack empties, the input is accepted only if no lookup was zero (`r10 & 1 == 0`), all 79 seats were removed (`r14 + 1 == 79`), all 79 blocks were used (`r13 == 79`) and the last voice is `r12 == 19`.

![the seat array, the stack machine and the binary tree](assets/the-last-choir/02-process.png)

### The tree

Every `r8 >= 4` removal pushes a child, and the same node later pushes a second child through type 1. The 79 removals therefore form a full binary tree with 79 nodes: 39 internal nodes (`r8` in `4..7`) and 40 leaves (`r8` in `0..3`). Removals happen in preorder (`r14` is the preorder index, which is also `f1`); table lookups happen in postorder and use blocks `0..78`.

Two details make the search much smaller. A leaf lookup is just

```
val = pos*73 + depth*91 + f0*357 + f2*491   (mod 2048)
```

because the leaf forces `r12 = 0`. And the incoming `r12` of a subtree never matters: every type 0 node overwrites `r12` with `f0` before using it, so a subtree is a function of `(pos, depth, f0, target, r13, size)` only.

### Target-directed search

The root is the last lookup, block 78, and its target voice is 19. For a subtree covering postorder blocks `[r13, r13+size-1]`, the root's lookup index is

```
val = base + f3*27 + r2*f3*6 + r2*41   (mod 2048)
base = pos*73 + depth*91 + f0*357 + f2*491
```

where `f3` is the left subtree's output voice and `r2` is the right subtree's output voice. For each internal value `v` in `4..7` and each non-zero entry of block `r13+size-1` equal to the target, the delta `val - base` is looked up in a precomputed table of all `(f3, r2)` pairs. The search then splits `size-1` into odd left and right sizes, recurses into the left subtree with target `f3`, and into the right subtree with target `r2`:

```
f0L = (3*f0 + 5*f2 + pos + depth) & 7
f0R = (3*f2 + f0 + f3 + r13 + s1) & 7
```

Failed states are memoized in a `2^24` open-addressing table, keyed by `(pos, depth, f0, target, r13, size)` packed into 35 bits. The root call is `sub(0, 0, 5, 19, 0, 79)`. The numba solver finds the preorder list in about a minute.

![the target-directed search: root target 19, delta pairs, splits and memoization](assets/the-last-choir/03-search.png)

### Reconstructing the flag

The returned `vlist` is the preorder sequence of `r8` values. Starting from `seats = 0..78`, for each `r14`:

```
idx = (11*f0 + 7*r14) % (79 - r14)
orig = seats.pop(idx)
arr[orig] = (v[r14] + f0 + r14) % 8
```

The final `arr` is mapped through `J7pQ3nWt`. Emulating the Linux `choir` binary on the resulting string prints `Accepted`.

### The script

`solve4.py` precomputes the block/value index and the `(f3, r2)` delta pairs, implements the target-directed subtree search with the failed-state memo, calls it at the root, reconstructs the seating order and checks the result against the emulated binary.

![solve4.py: precompute, memo, target-directed subtree search, root call](assets/the-last-choir/04-script.png)

The rendered run of `python3 solve4.py`:

![rendered transcript: the search returns ok, the reconstructed flag, and the emulated choir prints Accepted](assets/the-last-choir/05-solver.png)

```python
import numpy as np, time, sys
from numba import njit
from elftools.elf.elffile import ELFFile
sys.setrecursionlimit(100000)

f=open('img/choir','rb'); e=ELFFile(f)
ro=e.get_section_by_name('.rodata'); d=ro.data(); base=ro['sh_addr']
TABLE=np.frombuffer(d[0x2040-base:0x2040-base+79*2048], dtype=np.uint8).copy()
ALPHA=d[0x2021-base:0x2021-base+8].decode()
N=79

IDX=np.zeros((N*65,32),dtype=np.int32); CNT=np.zeros(N*65,dtype=np.int32)
for b in range(N):
    blk=TABLE[b*2048:(b+1)*2048]
    for i,v in enumerate(blk):
        if v:
            key=b*65+int(v); c=CNT[key]
            if c<32: IDX[key,c]=i; CNT[key]=c+1
PF3=np.zeros((2048,16),dtype=np.int32); PR2=np.zeros((2048,16),dtype=np.int32); PCNT=np.zeros(2048,dtype=np.int32)
for f3 in range(1,65):
    for r2 in range(1,65):
        delta=(f3*27 + r2*f3*6 + r2*41) & 0x7ff
        c=PCNT[delta]
        if c<16: PF3[delta,c]=f3; PR2[delta,c]=r2; PCNT[delta]=c+1
print('max cnt idx',CNT.max(),'max pcnt',PCNT.max(), flush=True)

vlist=np.zeros(N,dtype=np.int32)
MEMO=np.full(1<<24, -1, dtype=np.int64)
MASK=(1<<24)-1

@njit
def mhash(key):
    return ((key * np.int64(-7046029254386353131)) >> np.int64(40)) & MASK

@njit
def memo_has(key, MEMO):
    h=mhash(key)
    while True:
        v=MEMO[h]
        if v==key: return True
        if v==-1: return False
        h=(h+1)&MASK

@njit
def memo_add(key, MEMO):
    h=mhash(key)
    while True:
        v=MEMO[h]
        if v==key: return
        if v==-1:
            MEMO[h]=key; return
        h=(h+1)&MASK

@njit
def sub(pos, depth, f0, target, r13, size, TABLE, IDX, CNT, PF3, PR2, PCNT, vlist, MEMO):
    if size == 1:
        for v in range(4):
            f2 = v & 3
            val = (pos*0x49 + depth*0x5b + f0*0x165 + f2*0x1eb) & 0x7ff
            if TABLE[r13*2048 + val] == target:
                vlist[pos] = v
                return True
        return False
    key = np.int64(pos) | (np.int64(depth)<<7) | (np.int64(f0)<<11) | (np.int64(target)<<14) | (np.int64(r13)<<21) | (np.int64(size)<<28)
    if memo_has(key, MEMO):
        return False
    block = r13 + size - 1
    k2 = block*65 + target
    n = CNT[k2]
    if n == 0:
        memo_add(key, MEMO); return False
    for v in range(4,8):
        f2 = v & 3
        base = (pos*0x49 + depth*0x5b + f0*0x165 + f2*0x1eb) & 0x7ff
        f0L = (3*f0 + 5*f2 + pos + depth) & 7
        for ii in range(n):
            val = IDX[k2, ii]
            delta = (val - base) & 0x7ff
            for pi in range(PCNT[delta]):
                f3 = PF3[delta, pi]; r2 = PR2[delta, pi]
                for s1 in range(1, size-1, 2):
                    s2 = size - 1 - s1
                    if sub(pos+1, depth+1, f0L, f3, r13, s1, TABLE, IDX, CNT, PF3, PR2, PCNT, vlist, MEMO):
                        r13b = r13 + s1
                        f0R = (3*f2 + f0 + f3 + r13b) & 7
                        if sub(pos+1+s1, depth+1, f0R, r2, r13b, s2, TABLE, IDX, CNT, PF3, PR2, PCNT, vlist, MEMO):
                            vlist[pos] = v
                            return True
    memo_add(key, MEMO)
    return False

if __name__=='__main__':
    t0=time.time()
    ok=sub(0,0,5,19,0,79, TABLE, IDX, CNT, PF3, PR2, PCNT, vlist, MEMO)
    print('ok',ok,'time',time.time()-t0, flush=True)
    if ok:
        vl=[int(x) for x in vlist]
        print('vlist',vl)
        seats=list(range(N)); arr=[None]*N
        stack=[[5,0,0,0,0]]; sp=0; r14=0; r13=0; r12=0
        def push(sp, ent):
            if len(stack)<=sp: stack.append(ent)
            else: stack[sp]=ent
        while True:
            e=stack[sp]; typ=e[4]
            if typ==0:
                v=vl[r14]
                f0=e[0]; f2=v&3
                cur_idx=(11*f0 + 7*r14) % (N-r14)
                orig=seats.pop(cur_idx)
                arr[orig]=(v + f0 + r14) % 8
                e=[f0, r14, f2, 0, 0]
                if v<=3:
                    val=(r14*0x49 + sp*0x5b + f0*0x165 + f2*0x1eb) & 0x7ff
                    t=int(TABLE[r13*2048+val])
                    if sp==0: break
                    sp-=1; r13+=1; r12=t; r14+=1
                else:
                    e[4]=1
                    child_f0=(3*f0+5*f2+r14+sp)&7
                    stack[sp]=e; push(sp+1,[child_f0,0,0,0,0]); sp+=1; r14+=1
            elif typ==1:
                e2=[e[0],e[1],e[2],r12,2]
                child_f0=(3*e[2]+e[0]+r12+r13)&7
                stack[sp]=e2; push(sp+1,[child_f0,0,0,0,0]); sp+=1
            else:
                f0,f1,f2,f3,typ=e
                val=(f1*0x49 + sp*0x5b + f0*0x165 + f2*0x1eb + f3*0x1b + r12*f3*6 + r12*0x29) & 0x7ff
                t=int(TABLE[r13*2048+val])
                if sp==0: break
                sp-=1; r13+=1; r12=t
        print('arr',arr)
        flag='0xV01D{'+''.join(ALPHA[x] for x in arr)+'}'
        print('FLAG',flag)
        import emu_choir
        print('emulated choir:', emu_choir.run_main(flag.encode())[0])
```

## Flag

```
0xV01D{QWJ33nW3WJtpWt3JWWt7QJQWJ3J3nnn37QJ3p3pnJQpJ777WnppJQ3W7nWJ7ppQpQnQnWJ37JpQ7tpt}
```
