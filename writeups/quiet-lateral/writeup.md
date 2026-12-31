# Quiet Lateral

**Category:** Malware Analysis · **Points:** 404 · **Author:** 0xCicada · 64 solves

A four-part malware-analysis chain sealed in one 8.4 MB evidence container: a carved dropper, a 30-packet capture and an 8 MB memory image. Each artifact gives one configuration value (C2 host and port, drop directory, mutex, campaign ID), and each correct flag unlocks the next question.

## Challenge

> A finance workstation browsed a compromised site. The SOC sealed the recovered artifacts into a single evidence file.
>
> Analyze the evidence, reconstruct the sequence of events, and identify four configuration values: the command-and-control host and port, the drop directory, the mutex, and the campaign ID.
>
> All artifacts are synthetic. Analyze them offline. No outbound connections are required.
>
> Flag Format: 0xV01D{...}
>
> What is the command-and-control host and port?

Handout: `Quiet Lateral.evidence` (8,393,401 bytes, SHA-256 `e1a9f95a102aa21834d2bf862899b0a6d966b416d8f773c87728838c05e5b59d`). Four dialogs in sequence: the first asks for the C2 host and port (404 pts, 64 solves), then each correct flag opens the next: drop directory (398 pts), mutex (395 pts), campaign ID (395 pts).

![the Quiet Lateral challenge dialog](assets/quiet-lateral/01-challenge.png)

![the three follow-up dialogs, one unlock each](assets/quiet-lateral/02-questions.png)

## Solution

**The container.** `V01D-EVIDENCE` at 0, u16 version, u16 entry count = 5, then five 64-byte index entries at 0x20. An entry is `name[32] ^ 0x5A`, u32 offset, u32 size, and the crc32 split across two u32s (`lo = crc << 8`, `hi = crc >> 24`). All five CRCs check out, and the artifacts are carved back to back with `0xDEADBEEF` padding between them:

| name | offset | size | crc32 |
| --- | --- | --- | --- |
| README.txt | 0x000260 | 932 | ae0ac28c |
| dropper.img | 0x000644 | 401 | a8a82b67 |
| capture.pcap | 0x000815 | 2,431 | 95c5ccf6 |
| triage.raw | 0x0011d4 | 8,388,608 | fc7dc2e3 |
| _DECOY.cfg | 0x801214 | 101 | efa23e58 |

`README.txt` is the SOC's note: the artifacts are "a carved packed image with configuration blobs", "a short packet capture", "a triage memory image" and the README itself; the index names are "lightly obscured"; everything is synthetic and nothing should be contacted or executed.

![the container index, the XOR 0x5A name encoding, and where each artifact sits](assets/quiet-lateral/03-evidence.png)

**Part 1: C2 host and port.** `dropper.img` is an `MZ` header, 62 zeros, `V01DIMG`, `EV01DSTUB`, then tagged sections. The only key material in the whole case is here:

- `SEED:` 20 bytes XOR `0xA5` → `0xV01D.ddns.net:5552`
- `KCRC:` 4 bytes `8e 75 6a af` = crc32(`sha256(seed)[:16]`), the key check that confirms the key
- `PAY:` 51 bytes, repeating-key XOR with key `94ffe503bd5c909e14ac95594a936b90` = `sha256(seed)[:16]` → `V01D-STAGE2` · `C:\ProgramData\V01D\update` · `SLEEPMASK=1`
- `CFG:` 104 bytes and `IDCY:` 101 bytes: opaque blobs that the seed key does not open; the container calls IDCY `_DECOY.cfg`, and neither is needed for the four values

The pcap agrees with the seed: DNS `0xV01D.ddns.net` → `10.66.66.9`, then a TCP session to `10.66.66.9:5552`. The memory page `V01DNET` says `10.66.66.9:5552` too.

Flag 1: the host and port exactly as the SEED writes them:

```
0xV01D{0xV01D.ddns.net:5552}
```

![dropper.img: layout, SEED ^ 0xA5, the key check, and PAY ^ key](assets/quiet-lateral/04-dropper.png)

**Part 2: drop directory.** The decrypted PAY blob is three null-terminated strings: the stage-2 marker, the path the loader drops stage 2 to, and a sleep hint. The question asks what drop directory the loader uses, and the path in the blob is the answer: `C:\ProgramData\V01D\update`, single backslashes:

```
0xV01D{C:\ProgramData\V01D\update}
```

**Part 3: mutex.** `triage.raw` is a sparse 8 MB image: six live 4 KB pages and `0xCC` filler. Each live page starts with a tag:

| page | tag | content |
| --- | --- | --- |
| 0x100000 | V01DPROC | explorer.exe (pid 4), V01D-updater.exe (pid 3412) |
| 0x200000 | V01DMUTEX | `Global\V01D-7F3A2C` |
| 0x300000 | V01DNET | `10.66.66.9:5552` |
| 0x400000 | MZ + PAY | the same 51-byte stage-2 blob as in dropper.img |
| 0x500000 | V01DSLEEP | 105-byte blob + `SLEEPMASK=KEY3` |
| 0x600000 | V01DPROC / MUTEX / NET | `svchost.exe` · `Global\DECOY-1A2B3C` · `decoy.ddns.net:8443` |

The 0x600000 page is the planted decoy: its process, mutex and host are the "DECOY" ones. The implant's mutex is the one on the V01DMUTEX page:

```
0xV01D{Global\V01D-7F3A2C}
```

![triage.raw: the tagged pages, the real mutex and the decoy page](assets/quiet-lateral/05-memory.png)

**Part 4: campaign ID.** `capture.pcap` is 30 packets. The first few are noise (DNS `www.google.com`, an HTTP `GET /` to `93.184.216.34` with `Host: example.com`). The real traffic is DNS `0xV01D.ddns.net` → `10.66.66.9`, then a TCP session from `192.168.1.42:51234` to `10.66.66.9:5552` carrying 156 bytes in four frames. Reassembled by sequence number, each frame is `V1` · type · u16 length · body · 4-byte trailer:

- `01`: three TLVs: `01 000f "0xV01D.ddns.net"` (host), `02 0002 15 b0` (port 5552), `05 001c "ws/UR5Af0dNEgadpeKVGoOzGow=="`
- `02`: `01 00 00 00 "sleep=60000"`
- `09`: `"JK8vTPdLcp6axPAA8+nyq1CSXDM="` (20 bytes, opaque)
- `03`: `"upload:0xV01D\notes.txt"`

TLV 05 base64-decodes to 19 bytes (`c2cfd447901fd1d34481a76978a546a0ecc6a3`); XOR with the same 16-byte key as PAY gives the campaign ID:

```
0xV01D{V01D-CAMP-2026-0x9F}
```

![capture.pcap: the noise, the DNS lookup, the four V1 frames and the campaign decode](assets/quiet-lateral/06-pcap.png)

**The four values.**

| part | question | value |
| --- | --- | --- |
| 1 | C2 host and port | `0xV01D.ddns.net:5552` |
| 2 | drop directory | `C:\ProgramData\V01D\update` |
| 3 | mutex | `Global\V01D-7F3A2C` |
| 4 | campaign ID | `V01D-CAMP-2026-0x9F` |

The decoys are the `_DECOY.cfg` artifact, the 0x600000 memory page (`svchost.exe`, `Global\DECOY-1A2B3C`, `decoy.ddns.net:8443`), the Google/example.com packets, and the opaque blobs (CFG, IDCY, the sleep blob, frame 09). The container index, the XOR layers and the `V1` framing are all custom, so the solve is one script.

### The script

`solve.py` walks the container, verifies every CRC, unpacks the dropper and its PAY blob, reassembles the TCP stream and decodes the `V1` frames, then reads the tagged pages out of `triage.raw` and prints the four flags.

```python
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
```

![solve.py with each block labelled](assets/quiet-lateral/07-script.png)

![rendered transcript: solve.py prints the container table, the decryptions and the four flags](assets/quiet-lateral/08-solver.png)

## Flag

```
0xV01D{0xV01D.ddns.net:5552}
0xV01D{C:\ProgramData\V01D\update}
0xV01D{Global\V01D-7F3A2C}
0xV01D{V01D-CAMP-2026-0x9F}
```

All four are exact, case-sensitive strings; the two paths use single backslashes.
