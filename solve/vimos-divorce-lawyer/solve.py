import itertools

DIVORCE = 48
OFFSET = {"A": 8, "B": 2, "C": 0}

filings = [
    ("23544D", "C", 47, True, None),
    ("CC5CC7", "A", 55, True, "23544D"),
    ("59618B", "A", 56, True, None),
    ("A7164E", "B", 49, False, "2AF2D4"),
    ("76DF91", "B", 46, True, None),
    ("642429", "C", 45, True, None),
    ("2AF2D4", "B", 48, True, None),
    ("99E974", "A", 57, True, "2AF2D4"),
    ("AC7D62", "C", 47, False, None),
]

rows = [(fid, branch, rec - OFFSET[branch], stamped, void) for fid, branch, rec, stamped, void in filings]
cancelled = set()
for fid, true, stamped, void in [(r[0], r[2], r[3], r[4]) for r in rows]:
    if stamped and void and true < DIVORCE:
        cancelled.add(void)
cases = [(true, fid) for fid, true, stamped, void in [(r[0], r[2], r[3], r[4]) for r in rows]
         if stamped and not void and true < DIVORCE and fid not in cancelled]
seal_date, seal_id = max(cases)
print("true dates:", ", ".join(f"{fid}@{true}{' VOID ' + void if void else ''}" for fid, _, true, _, void in rows))
print("timely voids cancel:", sorted(cancelled))
print("seal:", seal_id, seal_date)

revs = [
    ("0BB81B", "CBCE22", 1, -4, True),
    ("0BB81B", "0B0B83", 1, 31, True),
    ("EE6570", "8B465F", 2, -6, True),
    ("EE6570", "3FC13A", 5, 41, False),
    ("EE6570", "9A8770", 3, 38, True),
    ("EE6570", "3FC13A", 4, 16, True),
    ("EE6570", "9A8770", 2, 40, True),
    ("0BB81B", "CBCE22", 2, -5, True),
    ("0BB81B", "D730FA", 1, 21, True),
    ("EE6570", "3FC13A", 1, 19, True),
]
books = {}
for book, bill, rev, net, stamped in revs:
    if not stamped:
        continue
    cur = books.setdefault(book, {}).get(bill)
    if cur is None or rev > cur[0]:
        books[book][bill] = (rev, net)
for book, bills in books.items():
    print(book, {b: v for b, v in bills.items()}, "sum", sum(v[1] for v in bills.values()))
book = next(b for b, bills in books.items() if sum(v[1] for v in bills.values()) == 48)
order = [b for b, v in sorted(books[book].items(), key=lambda kv: -kv[1][1])]
print("receipt book:", book, "bills:", order)

words = ["FAX", "PEN", "INK", "TAX", "LAW"]
sigs = []
for p in itertools.permutations(words):
    pos = {w: i for i, w in enumerate(p)}
    if (abs(pos["INK"] - pos["LAW"]) == 3 and abs(pos["FAX"] - pos["INK"]) == 1
            and abs(pos["FAX"] - pos["TAX"]) == 3 and pos["TAX"] < pos["LAW"] and pos["PEN"] < pos["LAW"]):
        sigs.append("".join(w[0] for w in p))
print("witness:", sigs)

records = [
    ("21C495", "45515D", "A7164E", "C1147F", "PUBLIC", True),
    ("AC7D62", "50D9E8", "A7164E", "C1147F", "PUBLIC", False),
    ("45515D", "50D9E8", "642429", "C1147F", "MID", True),
    ("99E974", "76DF91", "A7164E", "C1147F", "PUBLIC", True),
    ("50D9E8", None, "A7164E", "C1147F", "SECRET", True),
    ("BE8D21", "223F09", "A7164E", "C1147F", "PUBLIC", True),
    ("223F09", "50D9E8", "A7164E", "C1147F", "MID", True),
    ("76DF91", None, "642429", "C1147F", "SECRET", True),
]
by_id = {r[0]: r for r in records}
for rid, parent, case, annex, cls, stamped in records:
    if cls != "PUBLIC" or not stamped:
        continue
    chain = [rid]
    cur = by_id[rid]
    ok = True
    while cur[1] is not None:
        par = by_id.get(cur[1])
        if not par or not par[5] or par[2] != cur[2] or par[3] != cur[3]:
            ok = False
            break
        chain.append(par[0])
        cur = par
    if ok and cur[4] == "SECRET":
        print("copy:", rid, "chain", " <- ".join(chain), "original", cur[0], "case", cur[2])
