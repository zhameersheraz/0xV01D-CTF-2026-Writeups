import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
EX = os.path.join(HERE, "extracted")
TABLE = "0123456789abcdefghijklmnopqrstuvwxyz_{}VD"
DOC = (1, 1, 2, 1, 3)

def step(state, p, n=1):
    a, sh, g = state
    gs, ss, A, B, C = p
    for _ in range(n):
        g = (g + gs) % 5
        sh = (sh + ss) % 3
        a = (a + A * g + B * sh + C) % 12
    return (a, sh, g)

def back(state, p, n=1):
    a, sh, g = state
    gs, ss, A, B, C = p
    for _ in range(n):
        a = (a - A * g - B * sh - C) % 12
        sh = (sh - ss) % 3
        g = (g - gs) % 5
    return (a, sh, g)

def consistent(night, p):
    s = night["samples"]
    for i in range(len(s) - 1):
        st = step((s[i][1], s[i][2], s[i][3]), p, s[i + 1][0] - s[i][0])
        if st != (s[i + 1][1], s[i + 1][2], s[i + 1][3]):
            return False
    return True

def main():
    nights = [json.loads(l) for l in open(os.path.join(EX, "nights.jsonl"), encoding="utf-8") if l.strip()]
    nights.sort(key=lambda n: n["night"])
    bad = [n for n in nights if not consistent(n, DOC)]
    print(f"nights: {len(nights)}  (documented profile {len(nights) - len(bad)}, misbehaving {len(bad)})")
    print("bad nights:", " ".join(str(n["night"]) for n in bad))

    alt = None
    for gs in range(1, 5):
        for ss in range(1, 3):
            for A in range(12):
                for B in range(12):
                    for C in range(12):
                        if consistent(bad[0], (gs, ss, A, B, C)):
                            alt = (gs, ss, A, B, C)
    assert alt and all(consistent(n, alt) for n in bad)
    print(f"fitted profile: gs={alt[0]} ss={alt[1]} A={alt[2]} B={alt[3]} C={alt[4]}")

    marked = 5
    chars = []
    for n in bad:
        t0, a, sh, g = n["samples"][0]
        st = back((a, sh, g), alt, t0 - marked)
        d = st[0] * 15 + st[1] * 5 + st[2]
        chars.append(TABLE[d])
        print(f"  night {n['night']:3d}  state@{marked} = ({st[0]}, {st[1]}, {st[2]})  d = {d:2d}  ->  {TABLE[d]}")
    print("message:", "".join(chars))

if __name__ == "__main__":
    main()
