import struct
import sys
import time

from elftools.elf.elffile import ELFFile

BIN = "extracted/meter"
ro = ELFFile(open(BIN, "rb")).get_section_by_name(".rodata")
data, base = ro.data(), ro["sh_addr"]
T = struct.unpack("<256I", data[0x22A4 - base:0x22A4 - base + 1024])
T2 = list(data[0x2260 - base:0x2260 - base + 7])
DX = (0, 1, 0, -1)
DY = (-1, 0, 1, 0)
START = (2, 3, 1, 0x11B, 0, 0)
TARGET = (9, 10, 1, 0x11ED4, 0x8F0, 0x64E6)
N = 26
MOVES = "FRL"

def step(x, y, h, esi, ecx, r15, i, c):
    if c == 0:
        edi = 1
    elif c == 1:
        h = (h + 1) & 3
        edi = 2
    else:
        h = (h + 3) & 3
        edi = 0
    x += DX[h]
    y += DY[h]
    if x < 0 or y < 0 or x > 15 or y > 15:
        return None
    rem = ((ecx // 30) + x + 2 * edi + 3 * y) % 7
    r8 = T[(y * 16 + x + 17 * i + 43 * h + 29 * rem) & 0xFF]
    a = r8 & 0x1FFF
    esi += a + (a // 5 if esi > 35999 else 0)
    ecx = ((r8 >> 13) & 0xFF) + T2[rem] + ecx
    r15 += r8 >> 21
    return (x, y, h, esi, ecx, r15)

def back(x, y, h, esi, ecx, r15, i):
    out = []
    for c in (0, 1, 2):
        if c == 0:
            hp, edi = h, 1
        elif c == 1:
            hp, edi = (h + 3) & 3, 2
        else:
            hp, edi = (h + 1) & 3, 0
        xp, yp = x - DX[h], y - DY[h]
        if not (0 <= xp <= 15 and 0 <= yp <= 15):
            continue
        for rem in range(7):
            r8 = T[(y * 16 + x + 17 * i + 43 * h + 29 * rem) & 0xFF]
            a = r8 & 0x1FFF
            ecx_prev = ecx - ((r8 >> 13) & 0xFF) - T2[rem]
            if ecx_prev < 0:
                continue
            if ((ecx_prev // 30) + x + 2 * edi + 3 * y) % 7 != rem:
                continue
            r15_prev = r15 - (r8 >> 21)
            if r15_prev < 0:
                continue
            d = esi - a
            if d > 35999:
                esi_prev = d - a // 5
                if esi_prev <= 35999:
                    continue
            else:
                esi_prev = d
                if esi_prev < 0:
                    continue
            out.append(((xp, yp, hp, esi_prev, ecx_prev, r15_prev), c))
    return out

def main():
    half = N // 2
    t0 = time.time()
    fwd = {START: 0}
    pow3 = 1
    for i in range(half):
        nxt = {}
        for st, code in fwd.items():
            for c in (0, 1, 2):
                ns = step(*st, i, c)
                if ns is not None:
                    nxt.setdefault(ns, code + c * pow3)
        fwd = nxt
        pow3 *= 3
        if i + 1 == half:
            print(f"forward  {half} moves : {len(fwd):,} states", flush=True)

    levels = [{TARGET: None}]
    cur = {TARGET}
    for depth in range(1, N - half + 1):
        i = N - depth
        nxt = {}
        for st in cur:
            for pst, c in back(*st, i):
                if pst not in nxt:
                    nxt[pst] = (st, c)
        levels.append(nxt)
        cur = set(nxt)
        if depth == N - half:
            print(f"backward {N - half} moves : {len(nxt):,} states", flush=True)

    meet = cur & fwd.keys()
    print("meeting states    :", len(meet))
    sols = []
    for st in meet:
        code = fwd[st]
        fwd_moves = []
        for _ in range(half):
            fwd_moves.append(code % 3)
            code //= 3
        back_moves = []
        s = st
        for depth in range(N - half, 0, -1):
            s, c = levels[depth][s]
            back_moves.append(c)
        moves = fwd_moves + back_moves
        route = "".join(MOVES[m] for m in moves)
        sols.append(route)
        print("ROUTE:", route)
    return sols

if __name__ == "__main__":
    sols = main()
    print("total routes:", len(sols))
