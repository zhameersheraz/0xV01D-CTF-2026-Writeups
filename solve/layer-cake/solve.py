import sys

cake = open("extracted/cake.txt", encoding="utf-8").read().rstrip("\n")
READ = {
    0: (96, 6977, 46886),
    1: (96, 6977, 37928),
    2: (96, 6977, 32023),
    3: (96, 6977, 32390),
    4: (96, 7119, 42095),
    5: (96, 7119, 48502),
}

def weigh(s):
    return len(s), sum(ord(c) for c in s) % 99991, sum((i + 1) * ord(c) for i, c in enumerate(s)) % 99991

def inv_reverse(s):
    return s[::-1]

def inv_swap(s):
    a = list(s)
    for i in range(0, len(a) - 1, 2):
        a[i], a[i + 1] = a[i + 1], a[i]
    return "".join(a)

def inv_rot(s, c):
    return s[c:] + s[:c]

def inv_shift(s, k):
    out = []
    for ch in s:
        if "A" <= ch <= "Z":
            out.append(chr((ord(ch) - 65 - k) % 26 + 65))
        elif "a" <= ch <= "z":
            out.append(chr((ord(ch) - 97 - k) % 26 + 97))
        else:
            out.append(ch)
    return "".join(out)

def inv_weave(s):
    return s[0::2] + s[1::2]

def candidates(s, move):
    if move == "rev":
        yield ("reverse", inv_reverse(s))
    elif move == "swap":
        yield ("swap-pairs", inv_swap(s))
    elif move == "rot":
        for c in range(1, len(s)):
            yield (f"rotate-left {c}", inv_rot(s, c))
    elif move == "shift":
        for k in range(1, 26):
            yield (f"shift-back {k}", inv_shift(s, k))
    elif move == "weave":
        yield ("weave", inv_weave(s))

MOVES = ["rev", "swap", "rot", "shift", "weave"]

def dfs(s, layer, used, trail):
    if layer == 0:
        return [(s, trail)]
    found = []
    for mv in MOVES:
        if mv in used:
            continue
        for name, cand in candidates(s, mv):
            if weigh(cand) == READ[layer - 1]:
                found += dfs(cand, layer - 1, used | {mv}, trail + [(layer - 1, name, cand)])
    return found

if __name__ == "__main__":
    assert weigh(cake) == READ[5], (weigh(cake), READ[5])
    sols = dfs(cake, 5, set(), [])
    print("solutions:", len(sols))
    for s, trail in sols:
        for layer, name, text in trail:
            print(f"layer {layer}  undo {name}")
        print()
        head, flag, tail = s.partition("0xV01D{")
        flag = flag + tail.split("}")[0] + "}"
        tail = tail.split("}", 1)[1]
        print("NOTE:", head.strip())
        print("     ", flag + tail)
