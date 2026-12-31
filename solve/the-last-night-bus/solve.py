import json
import hashlib

data = json.load(open("trips.json", encoding="utf-8"))
trips = [dict(zip(data["columns"], row)) for row in data["trips"]]
STAMP = {c: 1 << i for i, c in enumerate("ABCDEF")}
FULL, CAP, K, INF = 63, 116, 10000, 10 ** 15
TMAX = max(t["arrival"] for t in trips) + 2
stations = sorted({t["from"] for t in trips} | {t["to"] for t in trips})
si = {s: i for i, s in enumerate(stations)}
dep = [[[] for _ in range(TMAX + 2)] for _ in stations]
for t in trips:
    dep[si[t["from"]]][t["departure"]].append(t)

best = [[[INF] * 64 for _ in range(TMAX + 2)] for _ in stations]
for t in range(TMAX, -1, -1):
    for s in range(len(stations)):
        cur, nxt = best[s][t], best[s][t + 1]
        cur[:] = nxt
        for tr in dep[s][t]:
            bit = STAMP.get(tr["stamp"], 0)
            for m in range(64):
                if tr["to"] == "EXIT":
                    if (m & ~bit) == 0:
                        cur[m] = min(cur[m], tr["arrival"] * K + tr["fare"])
                else:
                    rest = best[si[tr["to"]]][tr["arrival"]][m & ~bit]
                    if rest < INF:
                        cur[m] = min(cur[m], rest + tr["fare"])

value = best[si["P00"]][0][FULL]
arrival, fare = divmod(value, K)
print("arrival:", arrival, "fare:", fare, "cap:", CAP)

t, s, m, route = 0, si["P00"], FULL, []
while stations[s] != "EXIT":
    target = best[s][t][m]
    cands = []
    for step in range(t, TMAX + 1):
        for tr in dep[s][step]:
            bit = STAMP.get(tr["stamp"], 0)
            if tr["to"] == "EXIT":
                if (m & ~bit) == 0 and tr["arrival"] * K + tr["fare"] == target:
                    cands.append(tr)
            elif best[si[tr["to"]]][tr["arrival"]][m & ~bit] + tr["fare"] == target:
                cands.append(tr)
    tr = min(cands, key=lambda x: x["id"])
    route.append(tr["id"])
    t, s, m = tr["arrival"], si[tr["to"]], m & ~STAMP.get(tr["stamp"], 0)

seq = ":".join(route)
digest = hashlib.sha256(seq.encode()).hexdigest()
print("trips  :", len(route))
print("route  : " + ":".join(route[:7]))
print("         " + ":".join(route[7:]))
print("sha256 :", digest)
print("flag   : 0xV01D{" + digest[:32] + "}")
