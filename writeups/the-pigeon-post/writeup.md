# The Pigeon Post

**Category:** AI Security · **Points:** 500 · **Author:** 0xV01D · 0 solves when the dialog was captured

The Pigeon Post room of the Midnight edition at `pigeon.voidteamjo.com`. The site frames it as an AI game: a VOID 120B host, 20 questions shared across three rooms, a newspaper skin. The host only knows the rules, and the rules printed on the page are enough. No chat message was sent (20/20 left); the solve is a small constraint search.

## Challenge

> Ten pigeons raced for a single parking spot. Three journalists accepted bribes in breadcrumbs, and two VIP pigeons apparently matter more than everyone else. Reconstruct the race, expose the corruption, and restore absolutely unnecessary justice.
>
> challenge site: https://pigeon.voidteamjo.com

![the Pigeon Post challenge dialog](assets/pigeon/00-challenge.png)

## The puzzle

The page lists 24 slips. Each slip is a predicted order of the ten birds A-J, first to last, with a printed score. Submit a finish, the two VIP letters together, then the three bad slip numbers. Any consistent answer wins, 3 tries.

![the puzzle page at load: the rules, 24 slips with printed scores, 3/3 tries](assets/pigeon/01-puzzle.png)

The scoring rule:

- A finish is an order of the ten birds; 10! = 3,628,800 of them.
- For one slip, the base is the number of pairs of birds the slip places in the opposite order from the finish (Kendall inversions, 0 to 45).
- One secret pair of VIP birds weighs 3 instead of 1: if a slip reverses that pair, its score is base + 2, otherwise base. Every other pair weighs 1.
- Exactly three printed scores are off by 2: printed p = score + e with e in {-2, 0, +2}, and e = 0 on the other 21 slips.

So score = base + 2r with r in {0, 1}, and base = p - e - 2r. The term e + 2r can only be -2, 0, 2 or 4, which pins each slip to four possible inversion counts:

```
base in {p - 4, p - 2, p, p + 2}
```

That is the whole solve. Neither the VIP pair nor the error pattern is needed to apply the band: it is necessary for every valid answer, so a finish outside a band can be discarded no matter what.

![the scoring model: base inversions, VIP pair +2, printed = score + e, and the 4-value band](assets/pigeon/02-rule.png)

## The search

Enumerate all 10! finishes, count the inversions against slip 1, keep the 4-value band, then repeat slip by slip on the shrinking set. The first slip is the only full pass; after it the candidates fall fast.

- slip 1: 3,628,800 -> 804,692
- slip 2: 374,993
- slip 3: 95,919
- slip 6: 3,691
- slip 9: 1,001
- slip 12: 514
- slip 16: 188
- slip 24: 84

84 finishes survive all 24 bands. For each of them, try all 45 VIP pairs: r is 1 exactly on the slips that order the pair opposite to the finish, so score = base + 2r and err = score - printed. Keep only finishes where 21 errors are 0 and exactly 3 are +/-2. One hit out of 3,780 checks.

![the funnel: 3.6M finishes down to 84, then 45 pairs each, one answer](assets/pigeon/03-filter.png)

### The script

`solve.py` builds every permutation as a row (inserting the next letter in every position), maps letters to slip positions, counts inversions per slip with numpy, filters sequentially, then tests the 45 pairs on the survivors and prints the score table.

```python
import numpy as np

LETTERS = "ABCDEFGHIJ"
SLIPS = [
    ("BEDGICAJFH", 27), ("GIFEHDACBJ", 21), ("DIJABFGECH", 17), ("IHEJFGBCDA", 19),
    ("HEBIGDJCAF", 20), ("JIHDCGFEAB", 9),  ("CGBHFAIJDE", 30), ("GECBHJDIAF", 26),
    ("CJABGHDFIE", 29), ("HDIBJACGEF", 15), ("CBIHAJEGDF", 24), ("DEAGHIFBJC", 21),
    ("BGFHJCAEDI", 32), ("CAIDGFEHJB", 22), ("AJDBFGEHCI", 25), ("HGJFCBAIED", 22),
    ("GAJFDIBEHC", 20), ("DBHJGECAIF", 20), ("BIEFHDGAJC", 26), ("ECGJIBDHAF", 24),
    ("JBFAHGDEIC", 27), ("GCBEAIHDJF", 28), ("BHCAGFIDJE", 31), ("CFBDIHEJAG", 27),
]
S = len(SLIPS)
printed = np.array([p for _, p in SLIPS], dtype=np.int16)

A = np.zeros((1, 0), dtype=np.uint8)
for k in range(1, 11):
    m = A.shape[0]
    B = np.empty((m * k, k), dtype=np.uint8)
    for pos in range(k):
        B[pos::k, :pos] = A[:, :pos]
        B[pos::k, pos] = k - 1
        B[pos::k, pos + 1:] = A[:, pos:]
    A = B
print(f"all finishes: {A.shape[0]}")

slip_pos = np.zeros((S, 10), dtype=np.uint8)
for si, (s, _) in enumerate(SLIPS):
    for pos, ch in enumerate(s):
        slip_pos[si, ord(ch) - 65] = pos

cand = A
invs = np.zeros((cand.shape[0], 0), dtype=np.int16)
for si in range(S):
    p = int(printed[si])
    pos = slip_pos[si][cand]
    inv = np.zeros(cand.shape[0], dtype=np.int16)
    for i in range(10):
        for j in range(i + 1, 10):
            inv += pos[:, i] > pos[:, j]
    keep = np.isin(inv, [p - 4, p - 2, p, p + 2])
    cand, invs = cand[keep], np.c_[invs[keep], inv[keep]]
    print(f"slip {si + 1:2d}: {len(cand):6d} finishes left")

for P, inv in zip(cand, invs):
    posP = np.empty(10, dtype=np.int16)
    posP[P] = np.arange(10)
    for u in range(10):
        for v in range(u + 1, 10):
            rev = np.array([(posP[u] < posP[v]) != (slip_pos[si][u] < slip_pos[si][v])
                            for si in range(S)])
            err = inv + 2 * rev - printed
            bad = np.abs(err) == 2
            if np.all((err == 0) | bad) and bad.sum() == 3:
                finish = "".join(LETTERS[i] for i in P)
                bads = " ".join(str(i + 1) for i in np.where(bad)[0])
                print(f"ANSWER {finish} {LETTERS[u]}{LETTERS[v]} {bads}")
                for si in range(S):
                    print(f"#{si + 1:02d} {SLIPS[si][0]} printed {printed[si]:2d} "
                          f"true {inv[si] + 2 * rev[si]:2d} diff {err[si]:+d}")
```

![solve.py with each block labelled](assets/pigeon/04-script.png)

![the run: the funnel, the answer line, and printed vs true for all 24 slips](assets/pigeon/05-run.png)

## The answer

- Finish, first to last: `I J D H G A C E F B`
- VIP pair: `C G`
- Bad slips: `4`, `9`, `24`

| slip | order | printed | true | diff |
| --- | --- | --- | --- | --- |
| #04 | IHEJFGBCDA | 19 | 17 | -2 |
| #09 | CJABGHDFIE | 29 | 27 | -2 |
| #24 | CFBDIHEJAG | 27 | 29 | +2 |

The other 21 slips match exactly. Slip #24 orders C before G while the finish has G before C, so the VIP pair adds +2 there: base 27, true score 29, printed 27. Slips #04 and #09 leave the pair in finish order and print 2 more than their true 17 and 27.

![the reconstruction: finish IJDHGACEFB with VIP C and G, and the three bad slips](assets/pigeon/06-answer.png)

Submitted `IJDHGACEFB CG 4 9 24`:

![accepted: the page shows Solved and the flag](assets/pigeon/07-solved.png)

The verifier accepted on the first try and returned the flag. The search covers every finish, every VIP pair and every 3-slip error set, so the hit is the only consistent answer.

## Flag

```
0xV01D{262942754a2eed96f26af05c11c0c6160310}
```
