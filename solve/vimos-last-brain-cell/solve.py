import itertools

BLACKOUT = 72
DRIFT = {"A": 7, "B": 2, "C": -1}

vp = [
    ("BC6ED6", "C", 71), ("BC6ED6", "A", 79), ("CC88B7", "A", 74),
    ("D898E4", "C", 70), ("D2D208", "B", 68), ("86894A", "A", 78),
    ("D898E4", "C", 70), ("2656D0", "A", 76), ("CC88B7", "B", 69),
    ("D2D208", "C", 65), ("86894A", "C", 69), ("2656D0", "B", 70),
]
by_id = {}
for ident, dev, dt in vp:
    real = dt - DRIFT[dev]
    by_id.setdefault(ident, []).append((dev, real))
print("voiceprint real ticks:")
for ident, rows in by_id.items():
    print(" ", ident, rows)
cands = []
for ident, rows in by_id.items():
    ticks = {}
    for dev, real in rows:
        ticks.setdefault(real, set()).add(dev)
    for real, devs in ticks.items():
        if len(devs) >= 2 and real < BLACKOUT:
            cands.append((real, ident, sorted(devs)))
print("corroborated pre-cut:", cands)
best = max(cands)
print("voiceprint:", best[1], best[0])

SNAP, ALIAS = 38, "8BD545"
events = [
    (38, "008D74", "008D74", "BC6ED6 > CC88B7"),
    (37, "8BD545", "E99396", "DE4F07 > CC88B7"),
    (38, "8BD545", "A392CD", "DELETE"),
    (36, "8BD545", "E99396", "CC88B7 > DE4F07"),
    (39, "8BD545", "E99396", "DELETE"),
    (37, "8BD545", "A392CD", "86894A > D2D208"),
]
slots = {}
for tick, alias, slot, ev in events:
    if alias == ALIAS and tick <= SNAP:
        cur = slots.get(slot)
        if cur is None or tick >= cur[0]:
            slots[slot] = (tick, ev)
print("custody last event per slot:", slots)
live = [(slot, tick, ev) for slot, (tick, ev) in slots.items() if ev != "DELETE"]
print("live slots:", live)
c_slot, c_tick, c_ev = max(live, key=lambda x: x[1])
prev, new = [s.strip() for s in c_ev.split(">")]
print("custody slip:", prev, c_slot, c_tick)

PATH_HEAD = "2C166B"
edges = [
    ("22970E", 85, "69BFC0", "59D657"),
    ("22970E", 86, "59D657", "END"),
    ("22970E", 85, "59D657", "A4F426"),
    ("22970E", 80, "7C8B7B", "59D657"),
    ("22970E", 87, "86A70D", "24BC5E"),
    ("22970E", 82, "2C166B", "86A70D"),
    ("22970E", 84, "7C8B7B", "69BFC0"),
    ("22970E", 83, "86A70D", "7C8B7B"),
    ("24BC5E", 86, "2C166B", "C3D672"),
]
SLOT, LIMIT = "22970E", 86
out = {}
for slot, tick, frm, to in edges:
    if slot == SLOT and tick <= LIMIT:
        cur = out.get(frm)
        if cur is None or tick > cur[0]:
            out[frm] = (tick, to)
print("newest edge per segment:", out)
path = [PATH_HEAD]
while path[-1] in out:
    path.append(out[path[-1]][1])
print("path head to tail:", path)
ids = path[:-1]
print("tail to head:", list(reversed(ids)))

words = ["BIT", "RAM", "CPU", "LOG", "EYE"]
sigs = []
for p in itertools.permutations(words):
    pos = {w: i for i, w in enumerate(p)}
    if (abs(pos["CPU"] - pos["EYE"]) != 1 and pos["BIT"] < pos["RAM"]
            and abs(pos["RAM"] - pos["CPU"]) == 3 and pos["LOG"] < pos["CPU"]
            and pos["BIT"] < pos["LOG"]):
        sigs.append(("".join(w[0] for w in p), p))
print("witness:", sigs)
print()
print("voiceprint:", f"Voiceprint {best[1]} {best[0]}")
print("custody:", f"Custody slip {prev} {c_slot} {c_tick}")
print("tape:", "Lost tape " + " ".join(list(reversed(ids)) + [sigs[0][0]]))
