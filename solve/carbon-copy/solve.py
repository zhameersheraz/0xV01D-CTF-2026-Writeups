import hashlib
import re
import struct
import sys
import zlib

from PIL import Image

FONT = {
    " ": "...../...../...../...../...../...../.....",
    "0": ".###./#...#/#..##/#.#.#/##..#/#...#/.###.",
    "1": "..#../.##../..#../..#../..#../..#../.###.",
    "2": ".###./#...#/....#/...#./..#../.#.../#####",
    "3": "####./....#/....#/.###./....#/....#/####.",
    "4": "...#./..##./.#.#./#..#./#####/...#./...#.",
    "5": "#####/#..../#..../####./....#/....#/####.",
    "6": "..##./.#.../#..../####./#...#/#...#/.###.",
    "7": "#####/....#/...#./..#../.#.../.#.../.#...",
    "8": ".###./#...#/#...#/.###./#...#/#...#/.###.",
    "9": ".###./#...#/#...#/.####/....#/....#/.###.",
    "C": ".####/#..../#..../#..../#..../#..../.####",
    "D": "####./#...#/#...#/#...#/#...#/#...#/####.",
    "F": "#####/#..../#..../####./#..../#..../#....",
    "K": "#...#/#..#./#.#../##.../#.#../#..#./#...#",
    "L": "#..../#..../#..../#..../#..../#..../#####",
    "P": "####./#...#/#...#/####./#..../#..../#....",
    "R": "####./#...#/#...#/####./#.#../#..#./#...#",
    "T": "#####/..#../..#../..#../..#../..#../..#..",
    "V": "#...#/#...#/#...#/#...#/#...#/.#.#./..#..",
    "W": "#...#/#...#/#...#/#.#.#/#.#.#/#.#.#/.#.#.",
    "X": "#...#/#...#/.#.#./..#../.#.#./#...#/#...#",
    "{": "...##/..#../..#../.#.../..#../..#../...##",
    "}": "##.../..#../..#../...#./..#../..#../##...",
    "_": "...../...../...../...../...../...../#####",
    "x": "...../...../#...#/.#.#./..#../.#.#./#...#",
}
REV = {v: k for k, v in FONT.items()}
COLS = ["roll", "tile", "pass", "reel", "first_seq", "blocks", "skip", "direction", "edge", "pins", "active"]


def varint(b, i):
    v = 0
    for k in range(9):
        c = b[i + k]
        if k == 8:
            return (v << 8) | c, i + 9
        v = (v << 7) | (c & 0x7f)
        if not (c & 0x80):
            return v, i + k + 1


def parse_record(p):
    hl, i = varint(p, 0)
    types = []
    j = i
    while j < hl:
        t, j = varint(p, j)
        types.append(t)
    vals = []
    pos = hl
    for t in types:
        if t == 0:
            vals.append(None)
        elif t == 1:
            vals.append(struct.unpack_from(">b", p, pos)[0]); pos += 1
        elif t == 2:
            vals.append(struct.unpack_from(">h", p, pos)[0]); pos += 2
        elif t == 3:
            vals.append(int.from_bytes(p[pos:pos + 3], "big", signed=True)); pos += 3
        elif t == 4:
            vals.append(struct.unpack_from(">i", p, pos)[0]); pos += 4
        elif t == 5:
            vals.append(int.from_bytes(p[pos:pos + 6], "big", signed=True)); pos += 6
        elif t == 6:
            vals.append(struct.unpack_from(">q", p, pos)[0]); pos += 8
        elif t == 8:
            vals.append(0)
        elif t == 9:
            vals.append(1)
        elif t >= 12:
            n = (t - 12) // 2 if t % 2 == 0 else (t - 13) // 2
            vals.append(p[pos:pos + n].hex() if t % 2 == 0 else p[pos:pos + n].decode(errors="replace"))
            pos += n
    return vals


def main(path):
    raw = open(path, "rb").read()
    print("image     :", path.split("/")[-1], len(raw), "bytes")
    print("sha256    :", hashlib.sha256(raw).hexdigest())
    print("sha256sums:", open(path.rsplit("/", 1)[0] + "/SHA256SUMS").read().split()[0])

    part = struct.unpack_from("<I", raw, 0x1be + 8)[0] * 512
    nsec = struct.unpack_from("<I", raw, 0x1be + 12)[0]
    bs = raw[part:part + 512]
    bps, spc, res, nfat, nroot, tot16, media, fatsz = struct.unpack_from("<HBHBHHBH", bs, 11)
    label = bs[43:54].decode(errors="replace").strip()
    print("partition :", hex(part), nsec, "sectors, FAT16, label", repr(label))
    root_off = part + (res + nfat * fatsz) * bps
    root = raw[root_off:root_off + nroot * 32]
    for i in range(nroot):
        e = root[i * 32:(i + 1) * 32]
        if e[0] == 0:
            break
        if e[11] & 0x08:
            continue
        nm = (b"?" + e[1:8]) if e[0] == 0xe5 else e[0:8]
        print("  root    :", nm.rstrip(b" ").decode(errors="replace") + "." + e[8:11].rstrip(b" ").decode(errors="replace"),
              "cluster", struct.unpack_from("<H", e, 26)[0], "size", struct.unpack_from("<I", e, 28)[0],
              "(deleted)" if e[0] == 0xe5 else "")

    blocks = {}
    bad = 0
    for m in re.finditer(b"DAQ2", raw):
        o = m.start()
        if o % 512:
            continue
        b = raw[o:o + 512]
        magic, reel, seq, crc = struct.unpack_from("<4sHHI", b, 0)
        if zlib.crc32(b[32:512]) & 0xffffffff == crc:
            blocks[(reel, seq)] = b[32:512]
        else:
            bad += 1
    print("daq2      :", len(blocks), "valid unique blocks,", bad, "bad copies skipped")

    recs = {}
    for m in re.finditer(rb"V-(731|713|137)", raw):
        o = m.start()
        for back in range(8, 17):
            st = o - back
            if raw[st] != 0x0c:
                continue
            try:
                rec = parse_record(raw[st:st + 64])
            except Exception:
                continue
            if len(rec) == 11 and isinstance(rec[0], str) and rec[0].startswith("V-"):
                recs[tuple(rec)] = st
                break
    rows = [dict(zip(COLS, rec)) for rec in recs]
    good = [r for r in rows if r["roll"] == "V-731" and isinstance(r["pins"], str)
            and len(r["pins"]) == 8 and r["pins"].isdigit()]
    print("receipts  :", len(rows), "recovered,", len(good), "V-731 production stripes")

    def decode(r):
        data = bytearray()
        for k in range(r["blocks"]):
            data += blocks[(r["reel"], (r["first_seq"] + k) & 0xffff)]
        lat = []
        prev = data[0]
        for i in range(2, len(data), 2):
            s, bus = data[i], data[i + 1]
            if r["edge"] == "R":
                if prev < 128 <= s:
                    lat.append(bus)
            elif prev >= 128 > s:
                lat.append(bus)
            prev = s
        return lat[r["skip"]:r["skip"] + 96]

    w, h = 960, 32
    img = [[0] * w for _ in range(h)]
    for r in good:
        pins = [int(c) for c in r["pins"]]
        for k, bus in enumerate(decode(r)):
            col = k if r["direction"] == "R" else 95 - k
            for bit in range(8):
                if ((bus >> bit) & 1) == r["active"]:
                    img[4 * pins[bit] + r["pass"]][96 * r["tile"] + col] = 1
    im = Image.new("1", (w, h), 0)
    px = im.load()
    for y in range(h):
        for x in range(w):
            px[x, y] = img[y][x]
    im.resize((w * 2, h * 2), Image.NEAREST).save(path.rsplit("/", 1)[0] + "/thermal.png")

    line = ""
    for ci in range(40):
        x0 = ci * 24
        pat = []
        for cy in range(7):
            row = ""
            for cx in range(5):
                ink = any(px[x0 + cx * 4 + dx, 2 + cy * 4 + dy] for dy in range(4) for dx in range(4))
                row += "#" if ink else "."
            pat.append(row)
        line += REV.get("/".join(pat), "?")
    print("line      :", repr(line))
    print("flag      :", line.strip())


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "img/press09.img")
