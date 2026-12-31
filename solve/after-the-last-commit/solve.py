import struct
import sqlite3
import hashlib
import tempfile
import os

P = 4096
base = open("dispatch.sqlite", "rb").read()
wal = open("journal.bin", "rb").read()
magic, ver, pgsz, ckpt, s1, s2, c1, c2 = struct.unpack(">IIIIIIII", wal[:32])

def cksum(data, a, b):
    for i in range(0, len(data), 8):
        x0, x1 = struct.unpack_from("<II", data, i)
        a = (a + x0 + b) & 0xFFFFFFFF
        b = (b + x1 + a) & 0xFFFFFFFF
    return a, b

assert magic == 0x377F0682 and pgsz == P and cksum(wal[:24], 0, 0) == (c1, c2)
pages = [bytearray(base[i * P:(i + 1) * P]) for i in range(len(base) // P)]
state, states = (c1, c2), []
for i in range((len(wal) - 32) // (24 + P)):
    off = 32 + i * (24 + P)
    hdr = wal[off:off + 24]
    pgno, dbsize = struct.unpack(">II", hdr[:8])
    state = cksum(hdr[:8] + wal[off + 24:off + 24 + P], *state)
    assert state == struct.unpack(">II", hdr[16:24]), "frame %d checksum" % i
    pages[pgno - 1] = bytearray(wal[off + 24:off + 24 + P])
    if not dbsize:
        continue
    path = tempfile.mktemp(suffix=".sqlite")
    open(path, "wb").write(b"".join(bytes(p) for p in pages[:dbsize]))
    con = sqlite3.connect(path)
    events = [r[0] for r in con.execute("select name from events order by rowid")]
    query = "select dispatch_id, code from dispatch where status='authorized' order by dispatch_id"
    rows = con.execute(query).fetchall()
    con.close()
    os.remove(path)
    states.append((i, events, rows))
    if "PURGE" in events:
        break

n = len(states)
print("commits scanned :", n, "· first PURGE commit is #%d (frame %d)" % (n, states[-1][0]))
frame, events, rows = states[-2]
print("state before it : #%d (frame %d) · last event %s · authorized %d" % (n - 1, frame, events[-1], len(rows)))
joined = ":".join(code for _, code in rows)
digest = hashlib.sha256(joined.encode()).hexdigest()
print("joined          :", joined[:47] + " ... (%d chars)" % len(joined))
print("sha256          :", digest)
print("flag            : 0xV01D{" + digest[:32] + "}")
