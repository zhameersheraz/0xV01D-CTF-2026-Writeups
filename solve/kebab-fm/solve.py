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
