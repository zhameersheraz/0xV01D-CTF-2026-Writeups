import json

data = json.load(open("state.json"))["data"]
CYCLES = data["cycles"]
S1, H1 = data["start"][0]
S2, H2 = data["start"][1]
E1, EH1 = data["end"][0]
E2, EH2 = data["end"][1]


def vals(s):
    return [ord(c) - 65 for c in s]


def key_of(a1, a2, h1, h2):
    raw = bytes(a1) + bytes(a2)
    return (int.from_bytes(raw, "big") << 8) | (h1 << 4) | h2


def spin(a, loop, odd):
    o = [a[p] for p in loop]
    for j in range(5):
        a[loop[j]] = o[j - 1] if odd else o[(j + 1) % 5]


def unspin(a, loop, odd):
    o = [a[p] for p in loop]
    for j in range(5):
        a[loop[j]] = o[(j + 1) % 5] if odd else o[j - 1]


def forward():
    table = {}
    a1, a2 = vals(S1), vals(S2)

    def rec(t, last, h1, h2, code):
        if t == 10:
            table.setdefault((key_of(a1, a2, h1, h2) << 3) | last, code)
            return
        for c in range(5):
            if c == last:
                continue
            loop = CYCLES[c]
            spin(a1, loop, h1 & 1)
            spin(a2, loop, h2 & 1)
            nh1 = (h1 + 1 + c + a1[loop[0]]) % 11
            nh2 = (h2 + 1 + c + a2[loop[0]]) % 11
            rec(t + 1, c, nh1, nh2, code | (c << (3 * t)))
            unspin(a1, loop, h1 & 1)
            unspin(a2, loop, h2 & 1)

    rec(0, -1, H1, H2, 0)
    return table


def backward(table):
    a1, a2 = vals(E1), vals(E2)
    path = [0] * 20
    sols = []

    def rec(t, next_c, h1, h2):
        if t == 9:
            base = key_of(a1, a2, h1, h2) << 3
            for last in range(5):
                if last == next_c:
                    continue
                code = table.get(base | last)
                if code is not None:
                    head = [(code >> (3 * i)) & 7 for i in range(10)]
                    sols.append(head + path[10:20])
            return
        for c in range(5):
            if c == next_c:
                continue
            loop = CYCLES[c]
            oh1 = (h1 - 1 - c - a1[loop[0]]) % 11
            oh2 = (h2 - 1 - c - a2[loop[0]]) % 11
            unspin(a1, loop, oh1 & 1)
            unspin(a2, loop, oh2 & 1)
            path[t] = c
            rec(t - 1, c, oh1, oh2)
            spin(a1, loop, oh1 & 1)
            spin(a2, loop, oh2 & 1)

    rec(19, -1, EH1, EH2)
    return sols


def run(prog):
    res = []
    for s, h in ((S1, H1), (S2, H2)):
        a = vals(s)
        for ch in prog:
            c = ord(ch) - 65
            loop = CYCLES[c]
            spin(a, loop, h & 1)
            h = (h + 1 + c + a[loop[0]]) % 11
        res.append(("".join(chr(65 + v) for v in a), h))
    return res


table = forward()
print(f"forward states after 10 commands: {len(table)}")
sols = backward(table)
print(f"programs meeting in the middle: {len(sols)}")
for sol in sols:
    prog = "".join("ABCDE"[c] for c in sol)
    print(f"PROGRAM {prog}")
    for i, ((got, gh), (es, eh)) in enumerate(zip(run(prog), ((E1, EH1), (E2, EH2))), 1):
        ok = got == es and gh == eh
        print(f"drum {i}: {got} h={gh}  target {es} h={eh}  ok={ok}")
