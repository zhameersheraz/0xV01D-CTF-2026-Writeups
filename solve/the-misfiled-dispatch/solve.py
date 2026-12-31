import json
import hashlib

data = json.load(open("trays.json", encoding="utf-8"))
ids = data["ids"]
n = len(ids)
idx = {x: i for i, x in enumerate(ids)}
edges = [(idx[a], idx[b]) for a, b in data["edges"]]
spacing = [(idx[a], idx[b], k) for a, b, k in data["spacing"]]
FULL = (1 << n) - 1
lo = lambda m: (m & -m).bit_length() - 1
hi = lambda m: m.bit_length() - 1

dom = [FULL] * n
changed = True
while changed:
    changed = False
    for a, b in edges:
        na = dom[a] & ((1 << hi(dom[b])) - 1)
        nb = dom[b] & ~((1 << (lo(dom[a]) + 1)) - 1)
        if na != dom[a]: dom[a] = na; changed = True
        if nb != dom[b]: dom[b] = nb; changed = True
    for a, b, k in spacing:
        nb = dom[b] & (dom[a] << k)
        na = dom[a] & (dom[b] >> k)
        if na != dom[a]: dom[a] = na; changed = True
        if nb != dom[b]: dom[b] = nb; changed = True
    for i in range(n):
        if not dom[i]:
            raise ValueError("domain wiped out at " + ids[i])
        if dom[i] & (dom[i] - 1) == 0:
            bit = dom[i]
            for j in range(n):
                if j != i and dom[j] & bit:
                    dom[j] &= ~bit
                    changed = True

order = [None] * n
for i in range(n):
    if dom[i] & (dom[i] - 1):
        raise ValueError("not pinned: " + ids[i])
    order[lo(dom[i])] = ids[i]

seq = ":".join(order)
digest = hashlib.sha256(seq.encode()).hexdigest()
pos = {x: p for p, x in enumerate(order)}
ok_edges = sum(1 for a, b in data["edges"] if pos[a] < pos[b])
ok_space = sum(1 for a, b, k in data["spacing"] if pos[b] - pos[a] == k)
print("pinned  : %d / %d positions" % (sum(1 for d in dom if d & (d - 1) == 0), n))
print("edges   : %d / %d hold" % (ok_edges, len(data["edges"])))
print("spacing : %d / %d hold" % (ok_space, len(data["spacing"])))
print("sha256  :", digest)
print("flag    : 0xV01D{" + digest[:32] + "}")
