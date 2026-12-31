import heapq
import json
import sys

import numpy as np

ALPHA = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-"
NROOM = 288

X = json.load(open("data/X.json"))
Y = json.load(open("data/Y.json"))
Z = json.load(open("data/Z.json"))
clock = json.load(open("data/clock.json"))


def row_totals(p):
    return [sum(r) for r in p["rows"]]


A = [row_totals(p) for p in X]
B = [row_totals(p) for p in Y]
C = [row_totals(p) for p in Z]
tx = [sum(a) for a in A]
ty = [sum(b) for b in B]
tz = [sum(c) for c in C]
TX = [sum(B[i][z] for i in range(32)) for z in range(24)]
TY = [sum(C[i][x] for i in range(24)) for x in range(32)]
TZ = [sum(A[i][y] for i in range(24)) for y in range(24)]


def match(P, T, n, totals):
    order = []
    for coord in range(n):
        cand = [i for i, p in enumerate(P)
                if p["phase"] == coord % 13 and totals[i] == T[coord]]
        if len(cand) != 1:
            raise ValueError("plate order is not unique at %d: %r" % (coord, cand))
        order.append(cand[0])
    if len(set(order)) != n:
        raise ValueError("duplicate plate")
    return order


ox = match(X, TX, 24, tx)
oy = match(Y, TY, 32, ty)
oz = match(Z, TZ, 24, tz)
print("[1] plate order: unique by plane totals (X %d, Y %d, Z %d)" % (len(ox), len(oy), len(oz)))

Xclue = [[X[ox[z]]["rows"][y] for y in range(24)] for z in range(24)]
Yclue = [[Y[oy[x]]["rows"][z] for z in range(24)] for x in range(32)]
Zclue = [[Z[oz[y]]["rows"][x] for x in range(32)] for y in range(24)]

V = np.full((32, 24, 24), -1, dtype=np.int8)
for x in range(32):
    for y in range(3, 24, 4):
        for z in range(3, 24, 4):
            V[x, y, z] = 1


def line_possible(clue, known):
    N = len(known)
    k = len(clue)

    def can_place(i, j):
        r = clue[j]
        if i + r > N:
            return False
        for p in range(i, i + r):
            if known[p] == 0:
                return False
        return True

    F = [[False] * (k + 1) for _ in range(N + 1)]
    F[0][0] = True
    for i in range(N + 1):
        for j in range(k + 1):
            if not F[i][j]:
                continue
            if i < N and known[i] != 1:
                F[i + 1][j] = True
            if j < k and can_place(i, j):
                r = clue[j]
                ni = i + r
                if j == k - 1:
                    F[ni][k] = True
                elif ni < N and known[ni] != 1:
                    F[ni + 1][j + 1] = True
    if not F[N][k]:
        return None

    B = [[False] * (k + 1) for _ in range(N + 1)]
    B[N][k] = True
    for i in range(N, -1, -1):
        for j in range(k, -1, -1):
            if i == N and j == k:
                continue
            ok = False
            if i < N and known[i] != 1 and B[i + 1][j]:
                ok = True
            if not ok and j < k and can_place(i, j):
                r = clue[j]
                ni = i + r
                if j == k - 1:
                    if B[ni][k]:
                        ok = True
                elif ni < N and known[ni] != 1 and B[ni + 1][j + 1]:
                    ok = True
            B[i][j] = ok

    masks = [0] * N
    for p in range(N):
        for j in range(k + 1):
            if F[p][j] and known[p] != 1 and B[p + 1][j]:
                masks[p] |= 1
                break
    for j in range(k):
        r = clue[j]
        for i in range(0, N - r + 1):
            if not F[i][j]:
                continue
            okplace = True
            for q in range(i, i + r):
                if known[q] == 0:
                    okplace = False
                    break
            if not okplace:
                continue
            ni = i + r
            if j == k - 1:
                if B[ni][k]:
                    for p in range(i, ni):
                        masks[p] |= 2
            else:
                if ni < N and known[ni] != 1 and B[ni + 1][j + 1]:
                    for p in range(i, ni):
                        masks[p] |= 2
                    masks[ni] |= 1
    return masks


lines = []
for z in range(24):
    for y in range(24):
        lines.append(([(x, y, z) for x in range(32)], Xclue[z][y]))
for x in range(32):
    for z in range(24):
        lines.append(([(x, y, z) for y in range(24)], Yclue[x][z]))
for x in range(32):
    for y in range(24):
        lines.append(([(x, y, z) for z in range(24)], Zclue[y][x]))

for it in range(1, 100):
    changes = 0
    for cells, clue in lines:
        known = [int(V[c]) for c in cells]
        masks = line_possible(clue, known)
        if masks is None:
            raise ValueError("contradiction in line")
        for c, m, kv in zip(cells, masks, known):
            if kv != -1:
                if not (m & (2 if kv == 1 else 1)):
                    raise ValueError("contradiction at known cell")
                continue
            if m == 1:
                V[c] = 0
                changes += 1
            elif m == 2:
                V[c] = 1
                changes += 1
            elif m == 0:
                raise ValueError("no option for cell")
    if changes == 0:
        break
if (V == -1).any():
    raise ValueError("volume not fully determined")
print("[2] volume: %d cells, %d ones" % (V.size, int(V.sum())))

chars = []
doors = []
for u in range(NROOM):
    xb = (u % 8) * 4
    yb = ((u // 8) % 6) * 4
    zb = (u // 48) * 4
    W = 0
    for z in range(4):
        for y in range(4):
            for x in range(4):
                k = x + 4 * y + 16 * z
                if V[xb + x, yb + y, zb + z]:
                    W |= 1 << k
    if ((W >> 60) & 0xF) != 0xF:
        raise ValueError("bits 60-63 are not all ones")
    chars.append(ALPHA[(W >> 54) & 0x3F])
    ds = []
    for off in (0, 18, 36):
        d = (W >> off) & 0x3FFFF
        if d == 0x3FFFF:
            continue
        dest = d & 0x1FF
        if dest >= NROOM:
            raise ValueError("bad door destination")
        ds.append((dest, (d >> 9) & 0xFF, (d >> 17) & 1))
    doors.append(ds)

in_push = [[] for _ in range(NROOM)]
out_pop = [[] for _ in range(NROOM)]
for p, ds in enumerate(doors):
    for dest, tag, act in ds:
        if act == 0:
            in_push[dest].append((p, tag))
        else:
            out_pop[p].append((dest, tag))
print("[3] rooms: %d, doors: %d (push %d, pop %d)" % (
    NROOM, sum(len(d) for d in doors),
    sum(len(v) for v in in_push), sum(len(v) for v in out_pop)))

dist = [[None] * NROOM for _ in range(NROOM)]
done = [[False] * NROOM for _ in range(NROOM)]
parent = [[None] * NROOM for _ in range(NROOM)]
heap = []
for p in range(NROOM):
    dist[p][p] = 0
    heapq.heappush(heap, (0, p, p))

while heap:
    d, a, b = heapq.heappop(heap)
    if done[a][b] or dist[a][b] != d:
        continue
    done[a][b] = True
    for p, t1 in in_push[a]:
        for q, t2 in out_pop[b]:
            if t1 == t2:
                nd = d + 2
                if dist[p][q] is None or nd < dist[p][q]:
                    dist[p][q] = nd
                    parent[p][q] = ("wrap", p, a, b, q)
                    heapq.heappush(heap, (nd, p, q))
    for c in range(NROOM):
        if done[c][a]:
            nd = dist[c][a] + d
            if dist[c][b] is None or nd < dist[c][b]:
                dist[c][b] = nd
                parent[c][b] = ("cat", c, a, b)
                heapq.heappush(heap, (nd, c, b))
    for c in range(NROOM):
        if done[b][c]:
            nd = d + dist[b][c]
            if dist[a][c] is None or nd < dist[a][c]:
                dist[a][c] = nd
                parent[a][c] = ("cat", a, b, c)
                heapq.heappush(heap, (nd, a, c))

entry = clock["entry"]
exit_ = clock["exit"]
L = dist[entry][exit_]
if L is None:
    raise ValueError("no balanced walk")
print("[4] shortest balanced walk: %d ticks" % L)

sys.setrecursionlimit(20000)


def room_at(p, q, t):
    if p == q and dist[p][q] == 0:
        return p
    par = parent[p][q]
    if par is None:
        raise ValueError("no derivation for pair")
    if par[0] == "wrap":
        _, p0, a, b, q0 = par
        lsub = dist[a][b]
        if t == 0:
            return p
        if t <= lsub + 1:
            return room_at(a, b, t - 1)
        if t == lsub + 2:
            return q
        raise ValueError("bad tick in wrap")
    _, p0, r, q0 = par
    l1 = dist[p][r]
    if t <= l1:
        return room_at(p, r, t)
    return room_at(r, q, t - l1)


ticks = clock["ticks"]
if max(ticks) > L:
    raise ValueError("tick is past the shortest walk")
out = []
for t in ticks:
    r = room_at(entry, exit_, t)
    out.append(chars[r])
text = "".join(out)
print("[5] clock: %d ticks, max %d" % (len(ticks), max(ticks)))
print("[6] chars: %s" % text)
print("FLAG = 0xV01D{%s}" % text)
