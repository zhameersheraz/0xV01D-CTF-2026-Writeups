import hashlib
import re
import sqlite3
import struct
import sys
import tempfile
import wave
import zlib
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else "NightShift")
BANK = 2 * 1024 ** 3
ROW = 65536
NROWS = BANK // ROW
BANKS = ["H27", "G10", "C81", "F92"]
PTR = {"H27": 201, "G10": 153, "C81": 193, "F92": 230}
REF_STRIPE = 184


def hms(t):
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t - h * 3600 - m * 60
    return f"{h:02d}:{m:02d}:{s:06.3f}"


def part1():
    sync = [l.split(",") for l in (ROOT / "studio/sync.csv").read_text().splitlines()[1:]]
    gps9 = [(int(r[1]), r[2]) for r in sync if r[0] == "9" and r[3] == "GPS"]
    t50 = 20 * 3600 + 59 * 60 + 50.0
    f9 = round((gps9[1][0] - gps9[0][0]) / 10.0, 1)
    t0 = t50 + (2 ** 24 - gps9[1][0]) / f9
    tick21 = int(round((21 * 3600 - t0) * f9))

    d = (ROOT / "studio/gpio.ring").read_bytes()
    ev = defaultdict(list)
    for i in range(0, len(d), 8):
        seq, tick, node, mask = struct.unpack("<HIBB", d[i:i + 8])
        ev[node].append((tick, mask))

    def timeline(node, ref_tick, freq):
        out = []
        for tick, mask in ev[node]:
            rel = ((tick - ref_tick + 2 ** 23) % 2 ** 24) - 2 ** 23
            out.append((rel / freq, tick, mask & 1, (mask >> 2) & 1))
        out.sort()
        return out

    def scan(events, t_sel0, t_sel1):
        prog = lamp = 0
        idx = 0
        for i, (t, tick, p, l) in enumerate(events):
            if t < t_sel0:
                prog, lamp = p, l
                idx = i + 1
            else:
                break
        state = [(t, tick, p, l) for t, tick, p, l in events[idx:] if t <= t_sel1 + 2]
        for i, (t, tick, p, l) in enumerate(state):
            prev_prog, prev_lamp = prog, lamp
            prog, lamp = p, l
            if prev_lamp == 0 and lamp == 1 and prog == 1 and t <= t_sel1:
                ok = True
                lamp_up = True
                off_start = None
                for t2, tick2, p2, l2 in state[i + 1:]:
                    if t2 >= t + 0.5:
                        break
                    if p2 == 0:
                        ok = False
                        break
                    if l2 == 0 and lamp_up:
                        lamp_up = False
                        off_start = t2
                    elif l2 == 1 and not lamp_up:
                        if t2 - off_start >= 0.050:
                            ok = False
                            break
                        lamp_up = True
                if ok and lamp_up:
                    return tick
        return None

    t9 = timeline(9, tick21, f9)
    t4 = timeline(4, 99122, 999.9)
    edge_tick = scan(t9, 6.400, 28.102)
    edge4 = scan(t4, 0.0, 6.400)
    return f"9|{edge_tick}|{hms(t0 + edge_tick / f9)}", edge_tick, edge4


def part2(edge_tick):
    wal = (ROOT / "studio/cue.db-wal").read_bytes()
    base = (ROOT / "studio/cue.db").read_bytes()
    magic, fmt, pgsz, ckpt, s1, s2, c1, c2 = struct.unpack(">IIIIIIII", wal[:32])
    n = (len(wal) - 32) // (24 + pgsz)
    db = bytearray(base)
    commits = []
    off = 32
    for i in range(n):
        pgno, dbsize, a, b, c, e = struct.unpack(">IIIIII", wal[off:off + 24])
        page = wal[off + 24:off + 24 + pgsz]
        off += 24 + pgsz
        start = (pgno - 1) * pgsz
        if len(db) < start + pgsz:
            db.extend(b"\x00" * (start + pgsz - len(db)))
        db[start:start + pgsz] = page
        if dbsize:
            commits.append((i + 1, bytes(db[:dbsize * pgsz])))
    chosen = None
    best = None
    with tempfile.TemporaryDirectory() as td:
        for idx, (frame, blob) in enumerate(commits):
            p = Path(td) / f"c{idx}.db"
            p.write_bytes(blob)
            con = sqlite3.connect(p)
            rev, tick, prog = con.execute("select revision,tick24,program from state").fetchone()
            con.close()
            age = (edge_tick - tick) % (1 << 24)
            if age < (1 << 23) and (best is None or age < best):
                best = age
                chosen = (idx, frame, rev, tick, prog)
    idx, frame, rev, tick, prog = chosen
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "c.db"
        p.write_bytes(commits[idx][1])
        con = sqlite3.connect(p)
        ch, slot = con.execute("select ch,slot from patch where ch=?", (prog,)).fetchone()
        cart, gen = con.execute("select cart,gen from deck where slot=?", (slot,)).fetchone()
        con.close()
    cart = f"{int(cart):06X}" if not isinstance(cart, str) else cart.upper()
    return f"{rev}|{prog}|{slot}|{cart}|{gen}", (rev, tick)


def part3(edge_tick):
    d = (ROOT / "studio/uplink.pcap").read_bytes()
    off = 24
    frags = defaultdict(dict)
    qk = {}
    while off + 16 <= len(d):
        ts, tu, incl, orig = struct.unpack("<IIII", d[off:off + 16])
        off += 16
        pkt = d[off:off + incl]
        off += incl
        eth = pkt[14:]
        ihl = (eth[0] & 0xF) * 4
        sp, dp, ln, cs = struct.unpack(">HHHH", eth[ihl:ihl + 8])
        pl = eth[ihl + 8:ihl + ln]
        if sp != 5066 and pl[:2] == b"Q2":
            tx = struct.unpack(">H", pl[2:4])[0]
            frags[(sp, tx)][pl[4]] = (pl[5], pl[6:])
        elif sp == 5066 and pl[:2] == b"QK":
            tx = struct.unpack(">H", pl[2:4])[0]
            qk[(dp, tx)] = (pl[4:8].hex().upper(), struct.unpack("<I", pl[8:12])[0], pl[12])
    cart, gen = "A95D27", 12
    loads = []
    for (port, tx), f in sorted(frags.items()):
        cnt = next(iter(f.values()))[0]
        if len(f) < cnt:
            continue
        raw = b"".join(f[i][1] for i in sorted(f))
        try:
            dec = zlib.decompress(raw)
        except Exception:
            continue
        if len(dec) != 36 or dec[:3].hex().upper() != cart or dec[3] != gen:
            continue
        req = struct.unpack("<I", dec[4:8])[0]
        segs = [struct.unpack("<IH", dec[8 + 6 * i:14 + 6 * i]) for i in range(4)]
        crc = f"{struct.unpack('<I', dec[32:36])[0]:08X}"
        ok = (zlib.crc32(dec[:32]) & 0xFFFFFFFF) == struct.unpack("<I", dec[32:36])[0]
        reply = qk.get((port, tx))
        if not ok or reply is None:
            continue
        rtx, tick, status = reply
        if status != 0:
            continue
        if ((edge_tick - tick) % (1 << 24)) < (1 << 23) and tick != edge_tick:
            loads.append((tick, port, tx, crc, segs, req))
    loads.sort()
    tick, port, tx, crc, segs, req = loads[-1]
    segtxt = "|".join(f"{s}+{c}" for s, c in segs)
    return f"{port}|{tx}|{tick}|{crc}|{segtxt}", segs, loads


def order(s, oA, oB):
    if s < 16384:
        p = s % 4
        L = oA
    else:
        p = (-(s - 16384)) % 4
        L = oB
    return [L[(p + k) % 4] for k in range(4)]


def part4(segs):
    f = open(ROOT / "raid/quad.raw", "rb")
    line = {}
    for l in (ROOT / "raid/linecheck.csv").read_text().splitlines()[1:]:
        a, b = l.split(",")
        line[int(b, 16)] = int(a)

    def read(bank, row):
        f.seek(BANKS.index(bank) * BANK + row * ROW)
        return f.read(ROW)

    def phys(bank, s):
        return (PTR[bank] + (s - REF_STRIPE)) % NROWS

    def crc_row(bank, s):
        return zlib.crc32(read(bank, phys(bank, s))) & 0xFFFFFFFF

    def calibrate(rows):
        cal = {}
        for s in rows:
            for b in BANKS:
                c = crc_row(b, s)
                if c in line and line[c] // 3 == s:
                    cal.setdefault(s, {})[line[c] - 3 * s] = BANKS.index(b)
        return cal

    def derive(cal, rows):
        base = 0 if rows[0] < 16384 else 16384
        orders = []
        for s in rows:
            o = [None] * 4
            used = set()
            for k, b in cal[s].items():
                o[k + 1] = b
                used.add(b)
            o[0] = (set(range(4)) - used).pop()
            orders.append(o)
        o0, o1 = orders
        step = 1 if (o0.index(o1[0]) - o0.index(o0[0])) % 4 == 1 else -1
        p0 = (step * (base - rows[0])) % 4
        first = [o0[(p0 + k) % 4] for k in range(4)]
        return first, step

    calA = calibrate((326, 327, 328))
    calB = calibrate((20428, 20429))
    oA, sA = derive(calA, (327, 328))
    oB, sB = derive(calB, (20428, 20429))

    errs = []
    for l in (ROOT / "raid/ddrescue.csv").read_text().splitlines()[1:]:
        serial, off, ln, st = l.split(",")
        row = int(off) // ROW
        s = (row - PTR[serial] + REF_STRIPE) % NROWS
        o = order(s, oA, oB)
        k = o.index(BANKS.index(serial))
        errs.append((s, k, None if k == 0 else 3 * s + k - 1))
    cart_secs = [sec for start, cnt in segs for sec in range(start, start + cnt)]
    bad = set(e[2] for e in errs if e[2] is not None)
    need = [sec for sec in cart_secs if sec in bad]
    ans = "|".join([",".join(map(str, oA)), f"{sA:+d}", ",".join(map(str, oB)), f"{sB:+d}", ",".join(map(str, need))])
    return ans, (oA, sA, oB, sB, errs, need)


def part5(segs, layout):
    oA, sA, oB, sB, errs, need = layout
    f = open(ROOT / "raid/quad.raw", "rb")

    def read(bank, row):
        f.seek(BANKS.index(bank) * BANK + row * ROW)
        return f.read(ROW)

    def rawsec(sec):
        s, k = divmod(sec, 3)
        o = order(s, oA, oB)
        rows = {BANKS.index(b): (PTR[b] + (s - REF_STRIPE)) % NROWS for b in BANKS}
        blks = [read(b, rows[i]) for i, b in enumerate(BANKS)]
        if not any(blks[o[k + 1]]):
            r = bytearray(ROW)
            for i in range(4):
                for j in range(ROW):
                    r[j] ^= blks[i][j]
            blks[o[k + 1]] = bytes(r)
        return blks[o[k + 1]]

    cart = [rawsec(sec) for start, cnt in segs for sec in range(start, start + cnt)]
    raw = b"".join(cart)
    h16 = hashlib.sha256(raw).hexdigest()[:16].upper()
    B = []
    for blk in cart:
        a = np.frombuffer(blk, dtype="<i2").reshape(-1, 2).astype(np.float64)
        B.append((a[:, 0] - a[:, 1]) / 2.0)
    B = np.concatenate(B)
    n = np.arange(32)
    c0 = np.exp(-2j * np.pi * 2048 * n / 16384)
    c1 = np.exp(-2j * np.pi * 4096 * n / 16384)
    e = np.array([np.sqrt(np.mean(B[i:i + 32] ** 2)) for i in range(0, len(B), 32)])
    runs = []
    i = 0
    hi = e > 250
    while i < len(hi):
        if hi[i]:
            j = i
            while j < len(hi) and hi[j]:
                j += 1
            runs.append((i * 32, j * 32))
            i = j
        else:
            i += 1
    sync = bytes.fromhex("55555555D391")
    frames = []
    for s0, s1 in runs:
        best = None
        for off in range(max(0, s0 - 100), s0 + 100):
            bits = []
            for k in range(128):
                w = B[off + k * 32:off + k * 32 + 32]
                bits.append(1 if abs(np.dot(w, c1)) > abs(np.dot(w, c0)) else 0)
            bs = bytes(sum(bits[i + j] << j for j in range(8)) for i in range(0, 128, 8))
            if bs[:6] != sync:
                continue
            seq, op, roll, job = struct.unpack("<HBBH", bs[6:12])
            crc = struct.unpack("<I", bs[12:16])[0]
            if crc == (zlib.crc32(bs[6:12]) & 0xFFFFFFFF):
                best = (seq, op, roll, job)
                break
        if best:
            frames.append(best)
    base = frames[0][0]
    frames.sort(key=lambda x: (x[0] - base) % 65536)
    prints = {}
    for seq, op, roll, job in frames:
        if op == 2:
            prints[(roll, job)] = seq
        elif op == 3 and (roll, job) in prints:
            del prints[(roll, job)]
    roll, job = max(prints, key=lambda k: (prints[k] - base) % 65536)
    seq = prints[(roll, job)]
    return f"{h16}|{seq}|{roll}|{job}", (roll, job, frames, cart)


def render_job(strips, roll, job):
    st = strips[(roll, job)]
    prev = bytearray(384)
    img = np.zeros((192, 384), dtype=np.uint8)
    for i in range(24):
        cur = bytes(a ^ b for a, b in zip(prev, st[i])) if i > 0 else st[i]
        prev = cur
        for x, b in enumerate(cur):
            for bit in range(8):
                img[i * 8 + bit, x] = (b >> bit) & 1
    return img


def load_strips():
    d = (ROOT / "booth/cache.prn").read_bytes()
    off = 0
    strips = defaultdict(dict)
    while off < len(d):
        roll, job, strip, mode, clen = struct.unpack("<BHBBH", d[off:off + 7])
        strips[(roll, job)][strip] = zlib.decompress(d[off + 7:off + 7 + clen])
        off += 7 + clen
    return strips


def glyphs_of(img):
    rows = img.sum(axis=1)
    lines = []
    inl = False
    for y, v in enumerate(rows):
        if v and not inl:
            y0 = y
            inl = True
        if not v and inl:
            lines.append((y0, y))
            inl = False
    if inl:
        lines.append((y0, len(rows)))
    out = []
    for y0, y1 in lines:
        band = img[y0:y1]
        cols = band.sum(axis=0)
        segs = []
        inc = False
        for x, v in enumerate(cols):
            if v and not inc:
                x0 = x
                inc = True
            if not v and inc:
                segs.append((x0, x))
                inc = False
        if inc:
            segs.append((x0, len(cols)))
        row = []
        for x0, x1 in segs:
            g = band[:, x0:x1]
            ys = np.where(g.any(axis=1))[0]
            g = g[ys[0]:ys[-1] + 1]
            row.append((g.shape[1], g.shape[0], np.packbits(g).tobytes()))
        out.append(row)
    return out


def learn(labels, tokens, text):
    from functools import lru_cache

    @lru_cache(None)
    def go(i, j):
        if i == len(tokens) and j == len(text):
            return ()
        if i == len(tokens) or j >= len(text):
            return None
        for k in (1, 2):
            if j + k > len(text):
                continue
            sub = text[j:j + k]
            if k == 1 and tokens[i] in labels and labels[tokens[i]] != sub:
                continue
            r = go(i + 1, j + k)
            if r is not None:
                return ((tokens[i], sub),) + r
        return None

    r = go(0, 0)
    for tok, sub in r:
        if len(sub) == 1:
            labels[tok] = sub


def consume(labels, toks, i, text):
    j = 0
    while j < len(text):
        g = toks[i]
        lab = labels.get(g)
        if lab is not None and text.startswith(lab, j):
            j += len(lab)
            i += 1
        elif lab is None and g[0] >= 20 and j + 2 <= len(text):
            labels[g] = text[j:j + 2]
            j += 2
            i += 1
        elif lab is None:
            labels[g] = text[j]
            j += 1
            i += 1
        else:
            return None
    return i


def ocr_receipt(img, roll, job, labels):
    gl = glyphs_of(img)
    learn(labels, gl[0], f"R{roll}#{job}/TX")
    learn(labels, gl[5], "BOOTH2/ONAIR")
    for ch, i in zip("POOL", range(4)):
        labels[gl[1][i]] = ch
    for ch, i in zip("KEY", range(5, 8)):
        labels[gl[1][i]] = ch
    for ch, i in zip("REPLAYOUT", range(9)):
        labels[gl[3][i]] = ch
    for ch, i in zip("RECALLS", range(7)):
        labels[gl[4][i]] = ch
    out = "".join(labels.get(g, "?") for g in gl[3][9:11])
    recall = "S" + "".join(labels.get(g, "?") for g in gl[4][7:11])
    key = "".join(labels.get(g, "?") for g in gl[1][8:13])
    toks = gl[2]
    i = consume(labels, toks, 0, "AIREDNAME")
    if i is None:
        return "?|?|?", None
    pool_tok = toks[i]
    i += 2
    rest = toks[i:]
    if len(rest) == 1 and "?" not in out:
        labels[rest[0]] = out
    pt = labels.get(pool_tok)
    if pt not in ("K", "R"):
        pt = "J" if pool_tok[0] <= 9 else "M"
    return f"{pt}-{out}|{key}|{recall}", (pt, out, key, recall)


def part6(roll, job, strips, labels):
    img = render_job(strips, roll, job)
    return ocr_receipt(img, roll, job, labels)


def part6_router():
    events = []
    for line in (ROOT / "booth/router.log").read_text().splitlines()[1:]:
        off, scene, tx, op, a1, a2 = line.split(",")
        events.append((int(off), scene, int(tx), op, int(a1), int(a2)))
    scene = "S2638"
    src = list(range(24))
    txs = defaultdict(list)
    for off, sc, tx, op, a1, a2 in events:
        if sc == scene and op != "UNITY":
            txs[tx].append((off, op, a1, a2))
    hit = None
    for tx in sorted(txs):
        ops = txs[tx]
        commit = [o for o in ops if o[1] == "COMMIT"]
        if not commit:
            continue
        cur = list(src)
        for off, op, a1, a2 in ops:
            if op == "SWAP":
                cur[a1], cur[a2] = cur[a2], cur[a1]
        src = cur
        if commit[0][0] == 98304:
            hit = (tx, commit[0][0], src[17])
    tx, at, inp = hit
    return f"{tx}|{at}|J-{inp:02d}", hit


def part7(cart):
    F = []
    for blk in cart:
        a = np.frombuffer(blk, dtype="<i2").reshape(-1, 2).astype(np.float64)
        F.append((a[:, 0] + a[:, 1]) / 2.0)
    F = np.concatenate(F)
    refs = {}
    for p in sorted((ROOT / "pbx").glob("*.wav")):
        w = wave.open(str(p), "rb")
        refs[p.stem] = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64)[:163840]
    out = []
    for q in (F[32768:98304], F[98304:163840]):
        best = None
        for name, ref in refs.items():
            for rate in (999, 1000, 1001):
                M = int((len(q) - 1) * rate / 1000) + 1
                pos = np.arange(M) * 1000.0 / rate
                i0 = np.floor(pos).astype(int)
                fr = pos - i0
                q2 = q[i0] * (1 - fr) + q[np.minimum(i0 + 1, len(q) - 1)] * fr
                L = len(q2)
                nfft = 1 << 19
                cc = np.fft.irfft(np.fft.rfft(ref, nfft) * np.conj(np.fft.rfft(q2, nfft)), nfft)[:len(ref) - L + 1]
                cs = np.concatenate([[0], np.cumsum(ref)])
                cs2 = np.concatenate([[0], np.cumsum(ref * ref)])
                s = cs[L:] - cs[:len(ref) - L + 1]
                s2 = cs2[L:] - cs2[:len(ref) - L + 1]
                var = s2 - s * s / L
                cov = cc - L * q2.mean() * (s / L)
                den = np.sqrt(np.sum((q2 - q2.mean()) ** 2) * np.maximum(var, 1e-9))
                corr = cov / den
                k = int(np.argmax(np.abs(corr)))
                c = float(corr[k])
                if best is None or abs(c) > abs(best[0]):
                    best = (c, name, k, rate)
        c, name, k, rate = best
        out.append(f"{name}|{k}|{rate}|{'+' if c > 0 else '-'}")
    return "|".join(out)


def part8(strips, receipts):
    ports = {}
    for l in (ROOT / "pbx/ports.csv").read_text().splitlines()[1:]:
        ref, bus, jack, c0, ce, role = l.split(",")
        ports[ref] = dict(bus=bus, jack=int(jack), c0=int(c0), ce=int(ce), role=role)
    latch = {}
    for l in (ROOT / "pbx/latch.csv").read_text().splitlines()[1:]:
        ref, c24, us = l.split(",")
        latch.setdefault(ref, []).append((int(c24), int(us)))
    aired2ref = {f"{p['bus']}-{p['jack']:02d}": ref for ref, p in ports.items()}
    freqs = {"low": [697, 770, 852, 941], "high": [1209, 1336, 1477, 1633]}
    keypad = {("low0", "high0"): "1", ("low0", "high1"): "2", ("low0", "high2"): "3", ("low0", "high3"): "A",
              ("low1", "high0"): "4", ("low1", "high1"): "5", ("low1", "high2"): "6", ("low1", "high3"): "B",
              ("low2", "high0"): "7", ("low2", "high1"): "8", ("low2", "high2"): "9", ("low2", "high3"): "C",
              ("low3", "high0"): "*", ("low3", "high1"): "0", ("low3", "high2"): "#", ("low3", "high3"): "D"}

    def digit(seg):
        x = seg.astype(np.float64)
        x = x - x.mean()
        n = np.arange(len(x))
        el = [abs(np.dot(x, np.exp(-2j * np.pi * f * n / 16384))) for f in freqs["low"]]
        eh = [abs(np.dot(x, np.exp(-2j * np.pi * f * n / 16384))) for f in freqs["high"]]
        return keypad[(f"low{int(np.argmax(el))}", f"high{int(np.argmax(eh))}")]

    info = {}
    for ref in sorted(ports):
        w = wave.open(str(ROOT / "pbx" / f"{ref}.wav"), "rb")
        a = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.int32)
        t = a[163840:]
        nz = t != 0
        runs = []
        i = 0
        while i < len(nz):
            if nz[i]:
                j = i
                while j < len(nz) and nz[j]:
                    j += 1
                if j - i >= 984:
                    runs.append((i, j))
                i = j
            else:
                i += 1
        digs = "".join(digit(t[a0:b0][int((b0 - a0) * 0.2):int((b0 - a0) * 0.8)]) for a0, b0 in runs[:5])
        l = latch[ref]
        us = l[0][1] + runs[4][0] * (l[1][1] - l[0][1]) / 98304.0
        info[ref] = (digs, us, runs[4][0])
    cands = []
    for aired, k, recall in receipts:
        ref = aired2ref[aired]
        digs, us, off = info[ref]
        if ports[ref]["role"] == "AIR" and k == digs:
            cands.append((us, ref, aired, k, recall))
    cands.sort()
    w = cands[0]
    s = cands[1]
    gap = s[0] - w[0]
    tail = info["68066E"][0]
    return f"{w[1]}|{s[1]}|{round(w[0])}|{round(gap)}|{tail}", cands


def verify(answers):
    html = (ROOT / "START.html").read_text(encoding="utf-8")
    keys = re.findall(r"'([0-9a-f]{64})'", html)
    out = []
    for i, a in enumerate(answers):
        h = hashlib.sha256(("SB26-recut/%d/%s" % (i + 1, a.upper().replace(" ", ""))).encode()).hexdigest()
        out.append(h == keys[i])
    return out


def main():
    a1, edge_tick, edge4 = part1()
    a2, st = part2(edge_tick)
    a3, segs, loads = part3(edge_tick)
    a4, layout = part4(segs)
    a5, (roll, job, frames, cart) = part5(segs, layout)
    strips = load_strips()
    labels = {}
    for key in sorted(strips):
        ocr_receipt(render_job(strips, key[0], key[1]), key[0], key[1], labels)
    a6r, rec = part6(roll, job, strips, labels)
    a6q, hit = part6_router()
    a6 = f"{a6r}|{a6q}"
    a7 = part7(cart)
    receipts = []
    for key in sorted(strips):
        text, info = ocr_receipt(render_job(strips, key[0], key[1]), key[0], key[1], labels)
        aired, k, recall = text.split("|")
        receipts.append((aired, k, recall))
    a8, cands = part8(strips, receipts)
    answers = [a1, a2, a3, a4, a5, a6, a7, a8]
    ok = verify(answers)
    print(f"studio: edge node 9 tick {edge_tick}, node 4 flicker {'none' if edge4 is None else edge4}")
    print(f"wal: last commit at edge rev {st[0]} tick {st[1]}")
    print("loads: " + "  ".join(f"tx{x[2]}@{x[0]}" for x in loads))
    print(f"quad: A {layout[0]} step {layout[1]:+d}, B {layout[2]} step {layout[3]:+d}, repairs {layout[5]}")
    print("fsk: " + "  ".join(f"{s}:op{op} r{r} j{j}" for s, op, r, j in frames))
    print(f"receipt: {a6r}   router: {a6q}")
    print("rank: " + "  ".join(f"{c[1]} {c[2]} {c[0]:.3f}us" for c in cands[:3]))
    print("")
    for i, (a, v) in enumerate(zip(answers, ok), 1):
        print(f"{i} {'OK ' if v else 'BAD'} {a}")
    print(f"verified {sum(ok)}/8 against START.html")


if __name__ == "__main__":
    main()
