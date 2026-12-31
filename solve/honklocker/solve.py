import hashlib
import io
import re
import struct
import zipfile

import numpy as np
from PIL import Image

SEVENZ = r"C:/Users/ASUS/Downloads/HonkLocker.7z"
WORD = "W7XKM4HP"


def rc4(data, key):
    s = list(range(256))
    j = 0
    for i in range(256):
        j = (j + s[i] + key[i % len(key)] + 0x48) & 0xff
        s[i], s[j] = s[j], s[i]
    out = bytearray()
    i = j = 0
    for n in range(0x300 + len(data)):
        i = (i + 1) & 0xff
        j = (j + s[i]) & 0xff
        s[i], s[j] = s[j], s[i]
        k = s[(s[i] + s[j]) & 0xff]
        if n >= 0x300:
            out.append(data[n - 0x300] ^ k)
    return bytes(out)


def pcap_frames(path):
    d = open(path, "rb").read()
    off = 24
    frames = []
    while off < len(d):
        _, _, incl, _ = struct.unpack("<IIII", d[off:off + 16])
        pkt = d[off + 16:off + 16 + incl]
        off += 16 + incl
        ip = pkt[14:]
        ihl = (ip[0] & 0xf) * 4
        seg = ip[ihl:struct.unpack(">H", ip[2:4])[0]]
        if ip[9] == 6:
            payload = seg[(seg[12] >> 4) * 4:]
            if payload[:4] == b"HONK":
                frames.append((payload[4], payload[7:]))
    return frames


def vm_run(prog, data, record=False):
    regs = [0] * 8
    flag = 0
    sil = 0
    pc = 0
    marks = []
    cmp_res = 0

    def op8(p):
        return prog[p] ^ ((29 * p + 0x48) & 0xff)

    def reg(p):
        return (prog[p] ^ (5 * p)) & 7

    while True:
        op = op8(pc)
        if op == 0xd1:
            rel = op8(pc + 1)
            sil = (3 * sil + rel) & 0xff
            pc = pc + 2 + rel
        elif op == 0xcb:
            pc = op8(pc + 1) | op8(pc + 2) << 8
        elif op == 0x43:
            regs[reg(pc + 1)] = op8(pc + 2)
            pc += 3
        elif op == 0x49:
            imm = op8(pc + 2) | op8(pc + 3) << 8 | op8(pc + 4) << 16 | op8(pc + 5) << 24
            regs[reg(pc + 1)] = imm
            pc += 6
        elif op == 0x2a:
            regs[reg(pc + 1)] = (regs[reg(pc + 1)] * regs[reg(pc + 2)]) & 0xffffffff
            pc += 3
        elif op == 0x78:
            regs[reg(pc + 1)] = (regs[reg(pc + 1)] + regs[reg(pc + 2)]) & 0xffffffff
            pc += 3
        elif op == 0xf2:
            regs[reg(pc + 1)] = regs[reg(pc + 2)]
            pc += 3
        elif op == 0xde:
            regs[reg(pc + 1)] >>= (prog[pc + 2] ^ ((29 * (pc + 2) + 8) & 0xff)) & 0x1f
            pc += 3
        elif op == 0x5d:
            regs[reg(pc + 1)] &= op8(pc + 2)
            pc += 3
        elif op == 0x7e:
            regs[reg(pc + 1)] = op8(regs[reg(pc + 2)])
            pc += 3
        elif op == 0x8a:
            if record:
                marks.append(sil)
            regs[reg(pc + 1)] ^= sil ^ regs[reg(pc + 2)]
            pc += 3
        elif op == 0x85:
            v = regs[0] & 0xff
            k = (8 - regs[reg(pc + 2)]) & 7 if flag else regs[reg(pc + 2)] & 7
            regs[reg(pc + 1)] = ((v << k) | (v >> ((8 - k) & 7))) & 0xff if k else v
            pc += 3
        elif op == 0xcd:
            data[regs[reg(pc + 1)] & 0xff] = regs[reg(pc + 2)] & 0xff
            pc += 3
        elif op == 0x16:
            regs[reg(pc + 1)] = data[regs[reg(pc + 2)] & 0xff]
            pc += 3
        elif op == 0x9c:
            regs[reg(pc + 1)] = (regs[reg(pc + 1)] + op8(pc + 2)) & 0xffffffff
            pc += 3
        elif op == 0x51:
            cmp_res = int(regs[reg(pc + 1)] == op8(pc + 2))
            pc += 3
        elif op == 0x57:
            imm = op8(pc + 1) | op8(pc + 2) << 8
            pc = imm if cmp_res == 0 else pc + 3
        elif op == 0x20:
            flag ^= 1
            pc += 1
        elif op == 0xdc:
            return bytes(data), marks
        else:
            raise SystemExit(f"bad op {op:#x} at {pc}")


def brain_inverse(L, prog):
    _, sil = vm_run(prog, bytearray(0x40), record=True)
    sbox = [prog[0x130 + t] ^ ((29 * (0x130 + t) + 0x48) & 0xff) for t in range(256)]
    inv = [0] * 256
    for i, v in enumerate(sbox):
        inv[v] = i
    kb = []
    r3 = 0x0060053e
    for _ in range(192):
        r3 = (r3 * 1664525 + 1013904223) & 0xffffffff
        kb.append((r3 >> 16) & 0xff)
    data = list(L)
    for r in range(11, -1, -1):
        data = [data[(13 * j + 9) & 15] for j in range(16)]
        old = [0] * 16
        for i in range(15, 0, -1):
            k = (i + r) & 7 if r % 2 == 0 else (8 - (i + r)) & 7
            t = ((data[i] - data[i - 1]) & 0xff) >> k | (((data[i] - data[i - 1]) & 0xff) << ((8 - k) & 7)) & 0xff
            old[i] = inv[t & 0xff] ^ sil[r * 16 + i] ^ kb[r * 16 + i]
        k = r & 7 if r % 2 == 0 else (8 - r) & 7
        t = ((data[0] - old[15]) & 0xff) >> k | (((data[0] - old[15]) & 0xff) << ((8 - k) & 7)) & 0xff
        old[0] = inv[t & 0xff] ^ sil[r * 16] ^ kb[r * 16]
        data = old
    return bytes(data)


def chacha_block(key32, nonce, ctr):
    def rotl(x, n):
        return ((x << n) | (x >> (32 - n))) & 0xffffffff

    def qr(s, a, b, c, d):
        s[a] = (s[a] + s[b]) & 0xffffffff
        s[d] = rotl(s[d] ^ s[a], 16)
        s[c] = (s[c] + s[d]) & 0xffffffff
        s[b] = rotl(s[b] ^ s[c], 11)
        s[a] = (s[a] + s[b]) & 0xffffffff
        s[d] = rotl(s[d] ^ s[a], 8)
        s[c] = (s[c] + s[d]) & 0xffffffff
        s[b] = rotl(s[b] ^ s[c], 5)

    st = list(struct.unpack("<4I", b"HONKhonkHONKhonk")) + list(struct.unpack("<8I", key32)) + [ctr] + list(struct.unpack("<3I", nonce))
    w = st[:]
    for _ in range(7):
        qr(w, 0, 4, 8, 12); qr(w, 1, 5, 9, 13); qr(w, 2, 6, 10, 14); qr(w, 3, 7, 11, 15)
        qr(w, 0, 5, 10, 15); qr(w, 1, 6, 11, 12); qr(w, 2, 7, 8, 13); qr(w, 3, 4, 9, 14)
    return b"".join(struct.pack("<I", (w[i] + st[i]) & 0xffffffff) for i in range(16))


def honk_decrypt(blob, key32):
    n = struct.unpack("<I", blob[4:8])[0]
    nonce, ct = blob[8:20], blob[20:20 + n]
    ks = b"".join(chacha_block(key32, nonce, i) for i in range((len(ct) + 63) // 64))
    return bytes(a ^ b for a, b in zip(ct, ks))


def gif_word(gif):
    im = Image.open(io.BytesIO(gif))
    fr = []
    for i in range(im.n_frames):
        im.seek(i)
        fr.append((np.array(im) > 127).astype(np.float32))
    blocks = np.array(fr).reshape(len(fr), 64, 5, 120, 5).mean(axis=(2, 4))
    x = (blocks > 0.5).astype(np.int8)
    m = np.abs(x[1:] ^ np.roll(x[:-1], 1, axis=2)).mean(axis=0)
    img = (m * 255).astype("uint8")
    Image.fromarray(img).resize((960, 512), Image.NEAREST).save("residual.png")
    for r in range(0, 64, 2):
        print("".join("#" if v > 0.35 else " " for v in m[r]))


def main():
    import py7zr
    with py7zr.SevenZipFile(SEVENZ, password="infected") as z:
        z.extractall("extracted")
    base = "extracted/honklocker/"
    frames = pcap_frames(base + "pond_traffic.pcap")
    nonce = frames[0][1]
    print("op1 nonce:", nonce.hex())
    dec = {}
    for op, body in frames[1:]:
        dec[op] = rc4(body, b"untitled_goose_k" + nonce + bytes([op]))
        print(f"op{op} -> {len(dec[op])} bytes")
    print("op4 text:", dec[4].decode())
    prog = dec[2]
    K = brain_inverse(dec[3], prog)
    print("brain inverse -> key:", K.hex())
    key32 = K + bytes(0xff ^ b for b in K[::-1])
    for name in ("secret_sourdough_recipe.txt.bread.honk", "hr_complaints.txt.bread.honk",
                 "employee_of_the_month.txt.bread.honk", "cctv_cam3.gif.bread.honk"):
        blob = open(base + "pond/" + name, "rb").read()
        pt = honk_decrypt(blob, key32)
        print("decrypted", name, "->", len(pt), "bytes")
        if name.startswith("cctv"):
            gif_word(pt)
        elif name.startswith("secret"):
            sealed = bytes.fromhex(re.search(r"([0-9a-f]{40,})", pt.decode()).group(1))
        elif name.startswith("hr"):
            print("   ", re.search(rb"0xV01D\{[^}]+\}", pt).group().decode(), "(bait)")
    ks = hashlib.scrypt(WORD.encode(), salt=b"kevin", n=32768, r=8, p=1, maxmem=128 * 1024 * 1024, dklen=len(sealed))
    print("flag:", bytes(a ^ b for a, b in zip(sealed, ks)).decode())


if __name__ == "__main__":
    main()
