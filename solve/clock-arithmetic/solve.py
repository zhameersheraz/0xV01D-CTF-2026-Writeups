import os

HERE = os.path.dirname(os.path.abspath(__file__))
EX = os.path.join(HERE, "extracted")

def shifts_from(plain, printed):
    p = [c for c in plain if c.isalpha()]
    c = [c for c in printed if c.isalpha()]
    assert len(p) == len(c)
    return [(ord(b.upper()) - ord(a.upper())) % 26 for a, b in zip(p, c)]

def main():
    lines = open(os.path.join(EX, "plaque.txt"), encoding="utf-8").read().split("\n")
    pairs = [(lines[0], lines[1]), (lines[3], lines[4]), (lines[6], lines[7])]
    first = None
    for i, (pl, pr) in enumerate(pairs, 1):
        sh = shifts_from(pl, pr)
        deltas = [(sh[j + 1] - sh[j]) % 26 for j in range(len(sh) - 1)]
        cycle = []
        for d in deltas:
            if d not in cycle:
                cycle.append(d)
        print(f"plaque {i}: shift[0]={sh[0]}  delta cycle = {cycle}")
        if first is None:
            first = (sh, cycle)
        else:
            assert first[0][: len(sh)] == sh and first[1] == cycle

    sh, cycle = first
    step_sum = sum(cycle) % 26
    period = 3
    while (period * step_sum) % 26 != 0:
        period += 3
    print(f"{len(cycle)} steps add {step_sum} (mod 26); {step_sum}*{period // 3} % 26 = 0  ->  period {period}")

    key_shifts = []
    s = sh[0]
    for i in range(period):
        key_shifts.append(s)
        s = (s + cycle[i % len(cycle)]) % 26
    key = "".join(chr(ord("A") + x) for x in key_shifts)
    print("key   =", key)

    msg = open(os.path.join(EX, "message.txt"), encoding="utf-8").read().strip()
    out, k = [], 0
    for ch in msg:
        if ch.isalpha():
            base = ord("A") if ch.isupper() else ord("a")
            out.append(chr((ord(ch) - base - key_shifts[k % period]) % 26 + base))
            k += 1
        else:
            out.append(ch)
    plain = "".join(out)
    cut = plain.index("0xV01D{")
    print("plain =", plain[:cut].rstrip())
    print("       ", plain[cut:])
    flag = plain[cut:].split("}")[0] + "}"
    print("FLAG  =", flag)

if __name__ == "__main__":
    main()
