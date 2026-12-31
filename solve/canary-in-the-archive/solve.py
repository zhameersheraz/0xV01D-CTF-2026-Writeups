import struct
import sys

data = open(sys.argv[1] if len(sys.argv) > 1 else "archive.img", "rb").read()
lba, count = struct.unpack_from("<II", data, 0x1BE + 8)
part = data[lba * 512:(lba + count) * 512]

bps, spc, reserved, nfats, root_entries = struct.unpack_from("<HBHBH", part, 11)
fat_sectors = struct.unpack_from("<H", part, 22)[0]
root_sectors = (root_entries * 32 + bps - 1) // bps
root_off = (reserved + nfats * fat_sectors) * bps
data_off = root_off + root_sectors * bps
fat = part[reserved * bps:(reserved + fat_sectors) * bps]


def chain(c):
    out = []
    while 2 <= c < 0xFFF8 and c not in out:
        out.append(c)
        c = struct.unpack_from("<H", fat, c * 2)[0]
    return out


def read_chain(c, size=None):
    raw = b"".join(part[data_off + (x - 2) * bps:data_off + (x - 1) * bps] for x in chain(c))
    return raw[:size] if size is not None else raw


def entries(raw):
    out = []
    for i in range(0, len(raw), 32):
        e = raw[i:i + 32]
        if len(e) < 32 or e[0] == 0:
            break
        if e[11] == 0x0F:
            continue
        base = e[0:8].decode("latin1").rstrip()
        ext = e[8:11].decode("latin1").rstrip()
        if base in (".", ".."):
            continue
        deleted = e[0] == 0xE5
        shown = ("_" + base[1:]) if deleted else base
        out.append((shown + ("." + ext if ext else ""), deleted, struct.unpack_from("<H", e, 26)[0], struct.unpack_from("<I", e, 28)[0]))
    return out


def find(ents, want):
    return next(e for e in ents if e[0].lstrip("_").upper() == want)


root = entries(part[root_off:root_off + root_sectors * bps])
web = find(root, "WEB")
web_entries = entries(read_chain(web[2]))
cache = find(web_entries, "CACHE")
cache_entries = entries(read_chain(cache[2]))

for name, deleted, cluster, size in root + web_entries + cache_entries:
    print(f"{name:16s} cluster={cluster:<4d} size={size:<6d} {'deleted' if deleted else 'live'}")

name, deleted, cluster, size = next(e for e in cache_entries if e[1] and e[0].endswith(".BMP"))
clusters = (size + bps - 1) // bps
bmp = part[data_off + (cluster - 2) * bps:data_off + (cluster - 2 + clusters) * bps][:size]
print("deleted", name, "recovered from clusters", cluster, "..", cluster + clusters - 1)

w, h = struct.unpack_from("<ii", bmp, 18)
bpp = struct.unpack_from("<H", bmp, 28)[0]
off = struct.unpack_from("<I", bmp, 10)[0]
blue = bmp[off:off + w * h * bpp // 8][0::3]
msg = bytearray()
for i in range(0, len(blue) - 7, 8):
    byte = 0
    for bit in blue[i:i + 8]:
        byte = (byte << 1) | (bit & 1)
    if byte == 0:
        break
    msg.append(byte)
print("BMP", w, "x", h, bpp, "bpp | blue LSBs, 8 bits, high first, raster order")
print(msg.decode())
