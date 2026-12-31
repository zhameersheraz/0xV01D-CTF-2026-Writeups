import numpy as np

LETTERS = "ABCDEFGHIJ"
SLIPS = [
    ("BEDGICAJFH", 27), ("GIFEHDACBJ", 21), ("DIJABFGECH", 17), ("IHEJFGBCDA", 19),
    ("HEBIGDJCAF", 20), ("JIHDCGFEAB", 9),  ("CGBHFAIJDE", 30), ("GECBHJDIAF", 26),
    ("CJABGHDFIE", 29), ("HDIBJACGEF", 15), ("CBIHAJEGDF", 24), ("DEAGHIFBJC", 21),
    ("BGFHJCAEDI", 32), ("CAIDGFEHJB", 22), ("AJDBFGEHCI", 25), ("HGJFCBAIED", 22),
    ("GAJFDIBEHC", 20), ("DBHJGECAIF", 20), ("BIEFHDGAJC", 26), ("ECGJIBDHAF", 24),
    ("JBFAHGDEIC", 27), ("GCBEAIHDJF", 28), ("BHCAGFIDJE", 31), ("CFBDIHEJAG", 27),
]
S = len(SLIPS)
printed = np.array([p for _, p in SLIPS], dtype=np.int16)

A = np.zeros((1, 0), dtype=np.uint8)
for k in range(1, 11):
    m = A.shape[0]
    B = np.empty((m * k, k), dtype=np.uint8)
    for pos in range(k):
        B[pos::k, :pos] = A[:, :pos]
        B[pos::k, pos] = k - 1
        B[pos::k, pos + 1:] = A[:, pos:]
    A = B
print(f"all finishes: {A.shape[0]}")

slip_pos = np.zeros((S, 10), dtype=np.uint8)
for si, (s, _) in enumerate(SLIPS):
    for pos, ch in enumerate(s):
        slip_pos[si, ord(ch) - 65] = pos

cand = A
invs = np.zeros((cand.shape[0], 0), dtype=np.int16)
for si in range(S):
    p = int(printed[si])
    pos = slip_pos[si][cand]
    inv = np.zeros(cand.shape[0], dtype=np.int16)
    for i in range(10):
        for j in range(i + 1, 10):
            inv += pos[:, i] > pos[:, j]
    keep = np.isin(inv, [p - 4, p - 2, p, p + 2])
    cand, invs = cand[keep], np.c_[invs[keep], inv[keep]]
    print(f"slip {si + 1:2d}: {len(cand):6d} finishes left")

for P, inv in zip(cand, invs):
    posP = np.empty(10, dtype=np.int16)
    posP[P] = np.arange(10)
    for u in range(10):
        for v in range(u + 1, 10):
            rev = np.array([(posP[u] < posP[v]) != (slip_pos[si][u] < slip_pos[si][v])
                            for si in range(S)])
            err = inv + 2 * rev - printed
            bad = np.abs(err) == 2
            if np.all((err == 0) | bad) and bad.sum() == 3:
                finish = "".join(LETTERS[i] for i in P)
                bads = " ".join(str(i + 1) for i in np.where(bad)[0])
                print(f"ANSWER {finish} {LETTERS[u]}{LETTERS[v]} {bads}")
                for si in range(S):
                    print(f"#{si + 1:02d} {SLIPS[si][0]} printed {printed[si]:2d} "
                          f"true {inv[si] + 2 * rev[si]:2d} diff {err[si]:+d}")
