import json
import hashlib
import re

src = open("case.js", encoding="utf-8").read()
case = json.loads(src[src.index("{"):src.rindex("}") + 1])
ev, checks = case["data"]["evidence"], case["checks"]

def rows(name):
    lines = [l for l in ev[name].strip().split("\n") if l.strip()]
    return [re.split(r"\s{2,}", l.strip()) for l in lines[1:]]

def mins(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)

T = 7 * 60 + 20
offset = {r[0]: int(r[1]) for r in rows("clocks.txt")}
a1 = [r[0] for r in rows("cameras.txt") if r[2] == "CLEAN" and mins(r[1]) - offset[r[0]] == T][0]

paw = {}
for tok in ev["alphabet.txt"].strip().split("\n")[1].split():
    if tok[:2] == "==":
        paw["=="] = tok[2]
    else:
        paw[tok[:2]] = tok[3]
paws = [l.split() for l in ev["paws.txt"].strip().split("\n") if l.strip()]
a2 = "".join(paw[s] for s in [l[2:] for l in paws if l[0] == a1 and l[1] == "ANIMAL"][0])

a3 = [r[2].replace(" -> ", "-") for r in rows("dispatch.txt") if r[0] == a2 and r[1] == "verified"][0]

a4 = ""
for place in a3.split("-"):
    hit = [r[1] for r in rows("blankets.txt") if r[0] == place + ":match" and "verified route" in r[1]][0]
    a4 += hit[hit.index("[") + 1:hit.index("]")]

a5 = [r[0] for r in rows("bowls.txt") if r[3] == a4 and mins(r[2]) - offset[r[1]] == T][0]
a6 = [r[2] for r in rows("rescued.txt") if r[0] == a5 and r[1] == "SAFE"][0]

answers = [a1, a2, a3, a4, a5, a6]
ok = True
for i in range(6):
    proof = hashlib.sha256(("kitten-check:" + ":".join(answers[:i + 1])).encode()).hexdigest()
    ok = ok and proof == checks[i]
    print("check %d  %-16s %s" % (i + 1, answers[i], "OK" if proof == checks[i] else "MISMATCH"))
joined = ":".join(answers)
digest = hashlib.sha256(joined.encode()).hexdigest()
print("all six checks:", ok)
print("joined:", joined)
print("flag: 0xV01D{" + digest[:32] + "}")
