import itertools
import re
import sys
from collections import Counter

BASE = sys.argv[1] if len(sys.argv) > 1 else "extracted/panes"
N = 9
DIRS = [(1, 0), (-1, 0), (0, 1), (0, -1)]


def around(cell):
    x, y = cell
    return [((x + dx) % N, (y + dy) % N) for dx, dy in DIRS]


adj = {}
for line in open(f"{BASE}/B_graph.txt"):
    m = re.match(r"(R\d+): (.*)", line.strip())
    if m:
        adj[m.group(1)] = m.group(2).split()
nodes = sorted(adj)

for perm in itertools.permutations(DIRS):
    pos = {"R00": (0, 0)}
    for i, v in enumerate(adj["R00"]):
        pos[v] = (perm[i][0] % N, perm[i][1] % N)
    while True:
        grew = False
        for u in nodes:
            if u in pos:
                continue
            seen = [pos[v] for v in adj[u] if v in pos]
            cand = set(around(seen[0])) if seen else set()
            for p in seen[1:]:
                cand &= set(around(p))
            cand -= set(pos.values())
            if len(cand) == 1:
                pos[u] = cand.pop()
                grew = True
        if not grew:
            break
    if len(pos) == 81:
        break

labels = {}
for line in open(f"{BASE}/B_legend.txt"):
    label, walk = re.match(r"cycle (.*?): (.*)", line.strip()).groups()
    walk = walk.split()
    steps = []
    for a, b in zip(walk, walk[1:]):
        dx = (pos[b][0] - pos[a][0]) % N
        dy = (pos[b][1] - pos[a][1]) % N
        steps.append({(1, 0): "E", (8, 0): "W", (0, 1): "N", (0, 8): "S"}[(dx, dy)])
    c = Counter(steps)
    wx, wy = (c["E"] - c["W"]) // N, (c["N"] - c["S"]) // N
    labels.setdefault(tuple(sorted((abs(wx), abs(wy)))), set()).add(label)

msg = ""
for line in open(f"{BASE}/A_rides.txt"):
    r, w = re.match(r"ride (\d+): ([FBLR]+)", line.strip()).groups()
    c = Counter(w)
    wx, wy = (c["F"] - c["B"]) // N, (c["L"] - c["R"]) // N
    key = tuple(sorted((abs(wx), abs(wy))))
    ch = next(iter(labels[key]))
    msg += ch
    print(f"ride {int(r):2d}  F={c['F']:2d} B={c['B']:2d} L={c['L']:2d} R={c['R']:2d}  winding=({wx:+d},{wy:+d})  key={key}  ->  {ch}")

print("message:", msg)
