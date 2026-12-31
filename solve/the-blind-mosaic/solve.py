import json
import hashlib
from functools import lru_cache

data = json.load(open("measurements.json", encoding="utf-8"))
N = 32
row_clues, col_clues = data["rows"], data["columns"]
grid = [[-1] * N for _ in range(N)]
for r, c, v in data["patches"]:
    grid[r][c] = v

def line(clue, known):
    """(can_be_1, can_be_0) per cell of one line; None if the line has no filling."""
    n, k = len(known), len(clue)
    def can(fix):
        @lru_cache(maxsize=None)
        def go(i, p):
            if i == k: return all(fix[q] != 1 for q in range(p, n))
            if p >= n: return False
            if fix[p] != 1 and go(i, p + 1): return True
            c = clue[i]
            if p + c <= n and all(fix[q] != 0 for q in range(p, p + c)):
                if p + c == n: return i == k - 1
                if fix[p + c] != 1 and go(i + 1, p + c + 1): return True
            return False
        return go(0, 0)
    if not can(known):
        return None
    one = [can(known[:q] + [1] + known[q + 1:]) for q in range(n)]
    zero = [can(known[:q] + [0] + known[q + 1:]) for q in range(n)]
    return one, zero

changed = True
while changed:
    changed = False
    for r in range(N):
        res = line(row_clues[r], grid[r])
        for c in range(N):
            if grid[r][c] == -1 and res[0][c] != res[1][c]:
                grid[r][c] = 1 if res[0][c] else 0
                changed = True
    for c in range(N):
        res = line(col_clues[c], [grid[r][c] for r in range(N)])
        for r in range(N):
            if grid[r][c] == -1 and res[0][r] != res[1][r]:
                grid[r][c] = 1 if res[0][r] else 0
                changed = True

assert all(v != -1 for row in grid for v in row), "not pinned"
text = "".join(str(v) for row in grid for v in row)
open("grid.txt", "w").write(text)
digest = hashlib.sha256(text.encode()).hexdigest()
print("known cells:", sum(1 for row in grid for v in row if v != -1), "/ 1024")
print("filled     :", text.count("1"), "of 1024")
print("sha256     :", digest)
print("flag       : 0xV01D{" + digest[:32] + "}")
for row in grid:
    print("".join("#" if v else "." for v in row))
