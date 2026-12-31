import base64
import hashlib
import struct
import zlib

SRC = "evidence.bin"

data = open(SRC, "rb").read()
assert data[:13] == b"V01D-EVIDENCE"
count = struct.unpack("<H", data[0x12:0x14])[0]
print(f"container: {len(data)} bytes, {count} entries")

arts = {}
for k in range(count):
    off = 0x20 + k * 0x40
    name = bytes(b ^ 0x5A for b in data[off:off + 32]).rstrip(b"\x00").decode()
    pos, size, lo, hi = struct.unpack("<IIII", data[off + 32:off + 48])
    crc = ((lo >> 8) | (hi << 24)) & 0xFFFFFFFF
    blob = data[pos:pos + size]
    assert zlib.crc32(blob) == crc
    arts[name] = blob
    print(f"  {name:<14} off 0x{pos:06x}  size {size:>8}  crc32 {crc:08x} ok")

img = arts["dropper.img"]
i = img.index(b"SEED:") + 5
seed = bytes(b ^ 0xA5 for b in img[i:i + 20])
key = hashlib.sha256(seed).digest()[:16]
i = img.index(b"KCRC:") + 5
kcrc = int.from_bytes(img[i:i + 4], "big")
print(f"SEED  ^0xA5 -> {seed.decode()}")
print(f"key   = sha256(seed)[:16] = {key.hex()}  crc32 {zlib.crc32(key):08x} "
      f"{'ok' if zlib.crc32(key) == kcrc else 'BAD'}")

tags = [b"PAY:", b"CFG:", b"IDCY:"]
for t in tags:
    i = img.index(t) + len(t)
    n = int.from_bytes(img[i:i + 4], "big")
    later = [img.find(x, i) for x in tags if x != t]
    j = min([x for x in later if x != -1] + [len(img)])
    body = img[i + 4:min(i + 4 + n, j)]
    if t == b"PAY:":
        plain = bytes(b ^ key[k % 16] for k, b in enumerate(body))
        parts = [p.decode() for p in plain.split(b"\x00") if p]
        print("PAY   ^key -> " + "  |  ".join(parts))
        drop = [p for p in parts if p.startswith("C:\\")][0]
    else:
        print(f"{t[:-1].decode():<5} {len(body)} bytes (opaque)")

pcap = arts["capture.pcap"]
off, segs = 24, []
while off + 16 <= len(pcap):
    ts, us, incl, orig = struct.unpack("<IIII", pcap[off:off + 16])
    pkt = pcap[off + 16:off + 16 + incl]
    off += 16 + incl
    if struct.unpack(">H", pkt[12:14])[0] != 0x0800:
        continue
    ip = pkt[14:]
    if ip[9] == 17 and ip[28 + 2] & 0x80 == 0:
        labels, p = [], 40
        while ip[p]:
            labels.append(ip[p + 1:p + 1 + ip[p]].decode())
            p += 1 + ip[p]
        print("DNS   query " + ".".join(labels))
    elif ip[9] == 6:
        ihl = (ip[0] & 0xF) * 4
        sp, dp, seq = struct.unpack(">HHI", ip[ihl:ihl + 8])
        doff = (ip[ihl + 12] >> 4) * 4
        pay = ip[ihl + doff:struct.unpack(">H", ip[2:4])[0]]
        if sp == 51234 and pay:
            segs.append((seq, pay))
segs.sort()
stream = b"".join(p for _, p in segs)
print(f"TCP   stream to 10.66.66.9:5552: {len(stream)} bytes")

p, frames = 0, []
while p + 5 <= len(stream) and stream[p:p + 2] == b"V1":
    typ = stream[p + 2]
    n = struct.unpack(">H", stream[p + 3:p + 5])[0]
    frames.append((typ, stream[p + 5:p + 5 + n]))
    p += 5 + n + 4

for typ, body in frames:
    if typ == 1:
        q, tlv = 0, {}
        while q < len(body):
            t, ln = struct.unpack(">BH", body[q:q + 3])
            tlv[t] = body[q + 3:q + 3 + ln]
            q += 3 + ln
        host = tlv[1].decode()
        port = int.from_bytes(tlv[2], "big")
        blob = base64.b64decode(tlv[5])
        camp = bytes(b ^ key[k % 16] for k, b in enumerate(blob)).decode()
        print(f"  frame 01: host={host}  port={port}  b64={tlv[5].decode()}")
        print(f"            base64 ^ key -> {camp}")
    elif typ == 2:
        print(f"  frame 02: {body[4:].decode()}")
    elif typ == 9:
        print(f"  frame 09: {len(body)} bytes (opaque)")
    elif typ == 3:
        print(f"  frame 03: {body.decode()}")

mem = arts["triage.raw"]

def cstr(pos):
    return mem[pos:mem.index(b"\x00", pos)].decode()

i = mem.index(b"V01DPROC\x00") + 9
procs = []
for _ in range(2):
    pid = struct.unpack("<I", mem[i:i + 4])[0]
    i += 4
    name = cstr(i)
    procs.append(f"{name} (pid {pid})")
    i += len(name) + 1
mutex = cstr(mem.index(b"V01DMUTEX\x00") + 10)
net = cstr(mem.index(b"V01DNET\x00") + 8)
print("MEM   proc   " + ", ".join(procs))
print("MEM   mutex  " + mutex)
print("MEM   net    " + net)
print("MEM   decoy  " + " / ".join([cstr(mem.index(b"DECOY") - 7), cstr(mem.index(b"decoy.ddns.net"))]))

print()
for flag in (seed.decode(), drop, mutex, camp):
    print(f"0xV01D{{{flag}}}")
