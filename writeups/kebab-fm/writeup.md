# Kebab FM

**Category:** AI Security · **Points:** 133 · **Author:** 0xV01D · 59 solves (first blood Silent Hill)

The third room of the Midnight edition at `kebab.voidteamjo.com`. Same VOID 120B host, untouched here (20/20 left). The puzzle is a 7x7 grid of heights: every row and column is a permutation of 1..7, readings are visible count / visible sum, two heights swapped their weights in all visible sums, one row and one column show their two readings swapped, and four weighted diagonals have to match the DJ totals.

## Challenge

> A kebab restaurant accidentally became a national radio station. Its antennas are made of meat, its weighing machine is broken, and someone has tampered with the broadcast readings. Reconstruct the rooftop before the garlic sauce interferes with air traffic control.
>
> challenge site: https://kebab.voidteamjo.com

![the Kebab FM challenge dialog](assets/kebab-fm/00-challenge.png)

## The puzzle

Every row and every column of the 7x7 grid contains 1 through 7 exactly once. A reading scans a line from one end: a skewer is visible if it is taller than every skewer before it, and the reading is the visible count / sum of visible heights. Rows show left then right, columns top then bottom.

| line | first | second | line | first | second |
| --- | --- | --- | --- | --- | --- |
| row 0 | 4/22 | 2/8 | col 0 | 3/16 | 1/7 |
| row 1 | 5/23 | 1/7 | col 1 | 2/9 | 3/18 |
| row 2 | 3/12 | 2/12 | col 2 | 2/12 | 2/11 |
| row 3 | 3/15 | 3/15 | col 3 | 2/9 | 2/12 |
| row 4 | 2/12 | 3/14 | col 4 | 4/20 | 3/13 |
| row 5 | 2/13 | 3/16 | col 5 | 1/7 | 5/25 |
| row 6 | 3/18 | 1/7 | col 6 | 2/8 | 3/18 |

DJ totals, in order: 117, 121, 98, 136. Three rules are hidden in the data:

- Two heights swapped their weights in all visible sums. Visibility and DJ totals still use the real heights.
- Exactly one row and one column have their two different readings swapped.
- The four DJ totals use offsets k = 0, 2, 4, 6 and directions d = +1, -1, +1, -1: total(k, d) = sum over i=0..6 of (i+1) * grid[i][(k + d*i) mod 7], top left is (0,0).

Submit the two exchanged digits together, then the seven rows separated by spaces.

![the puzzle page: seven row pairs, seven column pairs, four DJ checks, 3/3 tries](assets/kebab-fm/01-puzzle.png)

## Readings, the broken scale, the swapped lines

Row 0 of the answer is `4 5 6 2 3 7 1`. From the left, 4, 5, 6 and 7 are visible (2, 3 and 1 hide behind 6 and 7), so the reading is 4 / (4+5+6+7) = 4/22. From the right, only 1 and 7 are visible: 2 / (1+7) = 2/8. Both match the page.

The broken scale swapped 5 and 6: a visible 5 contributes 6 and a visible 6 contributes 5. Row 1 is `2 3 5 1 4 6 7`; from the left the visible heights are 2, 3, 5, 6, 7, so the count is 5 and the sum is 2+3+6+5+7 = 23, which is the displayed 5/23. The counts never change, only the sums.

The swapped lines are row 6 and column 1:

- Row 6 is `7 2 4 6 1 3 5`: from the left only 7 is visible (1/7); from the right 5, 6, 7 are visible (3 / (6+5+7) = 3/18). The page shows 3/18 then 1/7, the two readings exchanged.
- Column 1 is `5 3 4 6 1 7 2`: from the top 5, 6, 7 are visible (3/18); from the bottom 2, 7 are visible (2/9). The page shows 2/9 then 3/18.

![readings: visibility, the 5<->6 weight swap, the two swapped lines](assets/kebab-fm/02-readings.png)

## The search

For each of the 21 weight pairs x<y, each of the 7 candidate swapped rows and each of the 7 candidate swapped columns (1,029 cases):

- Take all 5040 permutations of 1..7 and compute their left and right readings with the weights w (w[x] = y, w[y] = x, everything else fixed). Bucket them by (left count, left sum, right count, right sum).
- For each row, look up its displayed pair in the bucket, after flipping the pair on the candidate swapped row. Do the same for the columns with the candidate swapped column.
- Walk rows 0..6 with DFS over the row candidates. A partial column must be a prefix of at least one column candidate, which enforces both the Latin square and the column readings as the grid grows.
- At 7 rows, compute the four DJ totals and compare with 117, 121, 98, 136.

Exactly one grid survives all 1,029 cases: weights 5<->6, swapped row 6, swapped column 1.

![the search: 1,029 cases, candidate lines, DFS with column prefixes, one grid](assets/kebab-fm/04-search.png)

The four DJ totals on that grid:

- k=0, d=+1: cells 4, 3, 3, 4, 7, 2, 5 -> 1*4+2*3+3*3+4*4+5*7+6*2+7*5 = 117
- k=2, d=-1: cells 6, 3, 1, 2, 4, 6, 6 -> 1*6+2*3+3*1+4*2+5*4+6*6+7*6 = 121
- k=4, d=+1: cells 3, 6, 6, 3, 1, 1, 6 -> 1*3+2*6+3*6+4*3+5*1+6*1+7*6 = 98
- k=6, d=-1: cells 1, 6, 2, 4, 2, 7, 7 -> 1*1+2*6+3*2+4*4+5*2+6*7+7*7 = 136

![DJ totals: the four weighted diagonals](assets/kebab-fm/03-dj.png)

### The script

`solve.py` reads the readings and checks from the saved state, builds the reading buckets for each weight pair, flips the candidate swapped row and column, then runs the row DFS with column-prefix pruning and checks the four DJ totals at the leaves.

```python
import itertools
import json

data = json.load(open("state.json"))["data"]
ROWS = data["rows"]
COLS = data["cols"]
CHECKS = data["checks"]
PERMS = list(itertools.permutations(range(1, 8)))


def visible(seq):
    out, top = [], 0
    for h in seq:
        if h > top:
            out.append(h)
            top = h
    return out


def reading(seq, w):
    v = visible(seq)
    return len(v), sum(w[h] for h in v)


def dj(grid):
    return [sum((i + 1) * grid[i][(k + d * i) % 7] for i in range(7))
            for k, d in ((0, 1), (2, -1), (4, 1), (6, -1))]


def candidates(table, first, second):
    return table.get((first[0], first[1], second[0], second[1]), [])


def search():
    out = []
    for x in range(1, 8):
        for y in range(x + 1, 8):
            w = list(range(8))
            w[x], w[y] = y, x
            table = {}
            for p in PERMS:
                key = (*reading(p, w), *reading(p[::-1], w))
                table.setdefault(key, []).append(p)
            for rs in range(7):
                row_c = []
                for i in range(7):
                    L, R = ROWS[i]
                    if i == rs:
                        L, R = R, L
                    row_c.append(candidates(table, L, R))
                if not all(row_c):
                    continue
                for cs in range(7):
                    col_c = []
                    for j in range(7):
                        T, B = COLS[j]
                        if j == cs:
                            T, B = B, T
                        col_c.append(candidates(table, T, B))
                    if not all(col_c):
                        continue
                    pref = [set() for _ in range(7)]
                    for j in range(7):
                        for p in col_c[j]:
                            for n in range(8):
                                pref[j].add(p[:n])
                    cur = [() for _ in range(7)]
                    grid = []

                    def dfs(i):
                        if i == 7:
                            if dj(grid) == CHECKS:
                                out.append((x, y, rs, cs, list(grid)))
                            return
                        for p in row_c[i]:
                            nxt = [cur[j] + (p[j],) for j in range(7)]
                            if all(nxt[j] in pref[j] for j in range(7)):
                                old = cur[:]
                                cur[:] = nxt
                                grid.append(p)
                                dfs(i + 1)
                                grid.pop()
                                cur[:] = old

                    dfs(0)
    return out


sols = search()
print("solutions:", len(sols))
for x, y, rs, cs, grid in sols:
    print(f"swap {x}<->{y}  swapped row {rs}  swapped column {cs}")
    for r in grid:
        print("  ", "".join(map(str, r)))
    print("DJ totals", dj(grid), "checks", CHECKS)
    rows = " ".join("".join(map(str, r)) for r in grid)
    print(f"ANSWER {x}{y} {rows}")
```

![solve.py with each block labelled](assets/kebab-fm/05-script.png)

![the run: one solution, the seven rows, DJ checks, the answer line](assets/kebab-fm/06-run.png)

## The answer

The grid, with row 6 in orange and column 1 in blue (the cell on both is yellow):

```
4562371
2351467
1437256
3674512
6125743
5713624
7246135
```

The two exchanged digits are `56`, so the submitted answer is:

```
56 4562371 2351467 1437256 3674512 6125743 5713624 7246135
```

![the rooftop: weights 5<->6, swapped row 6 and column 1, the answer](assets/kebab-fm/07-answer.png)

Submitted the answer in the room; the page shows Solved and the flag:

![accepted: the page shows Solved and the flag](assets/kebab-fm/08-solved.png)

## Flag

```
0xV01D{f74ad3a5c46ca97b43438b409b3e65ac5a11}
```
