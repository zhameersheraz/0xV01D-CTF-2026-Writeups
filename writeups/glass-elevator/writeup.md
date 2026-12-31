# Glass Elevator

**Category:** Crypto · **Difficulty:** Hard · **Points:** 192 · **Author:** 3xMB · 154 solves

A 9×9 tower with wrap-around corridors. The ride log is written in someone else's arrows, the plan is written in a clerk's room names, and the only thing the two archives agree on is how many times each loop winds around the tower.

## Challenge

> The Ashrat Tower is a strange building: nine by nine rooms, and every corridor that leaves through an outer wall comes back in through the opposite one. Its glass elevator keeps two kinds of records.
>
> The ride log (`panes/A_rides.txt`) lists closed rides as move words over F, B, L, R - but every ride was written down facing a different way, and nobody noted where on the ride the writing started. The archive room (`panes/B_graph.txt`, `panes/B_legend.txt`) keeps the building plan with the rooms renamed by a careless clerk, plus a set of marked cycles the old architect labeled with single characters.
>
> The plaque (`plaque.md`) describes the old building. The same architect prepared both archives. Read the message in ride-number order.

Handout: `glass-elevator-player.zip` with `README.md`, `plaque.md`, `panes/A_rides.txt` (24 rides, 168-169 letters each), `panes/B_graph.txt` (81 rooms, 4 corridors each) and `panes/B_legend.txt` (22 labelled cycles, 168-169 steps each).

![the Glass Elevator challenge dialog](assets/glass-elevator/01-challenge.png)

## Solution

**The plan.** `B_graph.txt` is 81 rooms of degree 4, and every room's four neighbours close up into a 9×9 grid that wraps at the border. Placing `R00` at `(0,0)` and its four neighbours on the four grid neighbours fixes every other room; the result is unique up to rotating/reflecting the grid.

![B_graph.txt rebuilt as a 9x9 torus](assets/glass-elevator/02-torus.png)

**The winding.** A closed walk on a torus can be reduced to two numbers: how far it travels right and up, divided by 9. For a ride word that is just `(F−B)/9` and `(L−R)/9`; for a legend cycle, convert the node list to E/W/N/S steps with the grid and count `(E−W)/9`, `(N−S)/9`.

Every ride and every legend cycle is closed, so both give a clean pair. The plaque says the ride record is only a turned copy of the same journey: turning the notebook or renaming a room can swap or flip the two axes, but it cannot change `{abs(wx), abs(wy)}`. And that pair is enough: no two different labels share one, and the three duplicates (`V`, `j`, `p`) are the same character.

So: compute the key for each of the 24 rides, look up the legend cycle with the same key, read its label, go in ride order.

![24 rides matched to legend labels by winding number](assets/glass-elevator/03-winding.png)

The matched labels spell the flag:

![solver output](assets/glass-elevator/04-solver.png)

CyberChef and dCode don't rebuild a graph from an adjacency list or match closed walks on a torus, so this one is a short script: grid embedding, two counts per ride, one dictionary lookup.

### The script

```python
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
```

![solve.py with each block labelled](assets/glass-elevator/05-script.png)

## Flag

```
0xV01D{z6ks8mpq2jkx5sma}
```
