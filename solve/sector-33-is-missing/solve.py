import struct
import zlib
import json
import hashlib

img = open("depot.img", "rb").read()
bps, spc, res, nfats, rootent, totsec, media, fatsz = struct.unpack_from("<HBHBHHBH", img, 11)
root_off = (res + nfats * fatsz) * bps
entry = img[root_off:root_off + 32]
start, size = struct.unpack_from("<HI", entry, 26)
print("root entry :", entry[0:11], "start cluster", start, "size", size)

def cluster_off(c):
    return (res + nfats * fatsz + rootent * 32 // bps + (c - 2) * spc) * bps

payload = bytearray()
c, n = start, 0
while c:
    frag = img[cluster_off(c):cluster_off(c) + 512]
    magic, nxt, used, crc = frag[496:500], *struct.unpack_from("<HHI", frag, 500)
    data = frag[:used]
    assert magic == b"DPOT" and used <= 496 and zlib.crc32(data) == crc, "fragment CRC failed"
    payload += data
    c, n = nxt, n + 1
print("fragments  :", n, "payload", len(payload), "of", size)
assert len(payload) == size
open("recovered.json", "wb").write(payload)
rows = json.loads(payload.decode("utf-8"))
good = sorted((r for r in rows if r["disposition"] == "verified"), key=lambda r: r["event"])
print("rows       :", len(rows), "verified", len(good))
joined = ":".join(r["value"] for r in good)
digest = hashlib.sha256(joined.encode()).hexdigest()
print("sha256     :", digest)
print("flag       : 0xV01D{" + digest[:32] + "}")
