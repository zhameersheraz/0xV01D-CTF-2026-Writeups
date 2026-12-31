# HonkLocker

**Category:** Malware Analysis · **Difficulty:** Hard · **Points:** 306 · **Author:** 0xV01D · 97 solves

A ransomware sample, a packet capture and four encrypted files. The C2 handshake hides the file key behind a little bytecode VM, and the last password is on camera 3.

## Challenge

> A bakery lost its recipe files overnight. Review a contained training sample, a packet capture and the recovered evidence.
>
> **Geese lie.** There is exactly one real flag, and it is the final step of the recipe. Anything else shaped like a flag is bait the actor left to waste your time.

Handout: `HonkLocker.7z` (password `infected`) with `honk.exe` (84,992 bytes), `pond_traffic.pcap`, and `pond/`: four encrypted `*.bread.honk` files plus the `HONK_README.txt` ransom note from "Gary, Goose, Senior Threat Actor".

![the HonkLocker challenge dialog](assets/honklocker/01-challenge.png)

## Solution

### The capture

The pcap has a lot of ordinary HTTP and DNS to `10.13.37.80` (`orders`, `cctv`, `search`, `pastebin` under `crumbandsons.test`), including a `pastebin /raw/flag` that returns base64 for `0xV01D{p34c3_w4s_n3v3r_4n_0pt10n}`, bait. The real traffic is one TCP session to `203.0.113.66:4665` with four frames that start with `HONK`. Frame layout: `HONK · op (1 byte) · len (u16 LE) · payload`.

![four HONK frames and what they decrypt to](assets/honklocker/02-pcap.png)

### The sample

`honk.exe` is a 64-bit MinGW PE. It imports only `BCryptGenRandom`, the CRT and a few `KERNEL32` calls (`LoadLibraryA` for winsock), and `.rdata` carries a tempting "[analyst note] … Recovered flag: 0xV01D{g00s3_l0ck3r_ch4ch4_r3v3rs3d}" that the code never prints. The flow in `main` is short:

- generate an 8-byte nonce, connect to port 4665 (the sample is pinned to `127.0.0.1`, the capture shows the real C2), send it as op 1;
- receive op 2 (561 bytes) and generate a random 16-byte key `K`;
- run the op 2 program over `K` (function at `0x1ff0`, "the goose brain") and send the 16-byte result as op 3;
- receive op 4 and print it.

Every payload after op 1 goes through `0x2f20`: an RC4 with a 25-byte key `"untitled_goose_k" + nonce + opcode`, whose KSA adds `0x48` to every step and whose PRGA throws away the first `0x300` bytes. Decrypting the capture gives the 561-byte VM program, the 16-byte op 3 (`f367fe4cf2d0d27d57e99eb828f58a8a`) and op 4: `[Mother Goose] Good goose. Egg received. Take the bread. Trust no farmer.`

### The goose brain

`0x1ff0` is a tiny bytecode VM: eight 32-bit registers, a 16-byte data buffer, one flag bit, and opcodes decoded as `prog[pc] ^ (29*pc + 0x48)` (register operands as `(prog[p] ^ 5*p) & 7`). The 561-byte program is a straight 12-round loop over the 16 bytes, with an S-box at offset `0x130` of the program, an LCG (`1664525`, `1013904223`) stepping once per byte for the round key, and a byte `sil` that the JMP instructions keep mixing in.

![what the VM does to the 16 bytes](assets/honklocker/03-brain.png)

Every step is invertible: undo the permutation, rotate back, invert the S-box, XOR the key byte and `sil`. Running the rounds from 11 down to 0 turns op 3 back into the key `8e56330b57a59947416eb403429b9141`.

### The files

`0x2760` encrypts each `*.bread` file as `HONK · u32 length · 12-byte nonce · ciphertext`. The cipher is ChaCha-shaped but not standard: the constants are `HONKhonkHONKhonk`, the 8 key words are `K + ~reverse(K)`, the counter is at word 12, and it runs **7** double rounds with rotations **16, 11, 8, 5** instead of the usual 10 rounds and 16, 12, 8, 7. With `K`, the four files decrypt to the recipe, `hr_complaints.txt.bread`, `employee_of_the_month.txt.bread` and `cctv_cam3.gif.bread`.

![the recipe, the scrypt rule, and the bait flag in HR](assets/honklocker/04-files.png)

### The word on camera 3

The recipe's final step is a 53-byte sealed blob: `keystream = scrypt(word, salt="kevin", N=32768, r=8, p=1)`, `final step = sealed XOR keystream`, and the word is 8 characters `A-Z 0-9`. The hint points at camera 3: "Pause the tape and there is nothing there. He only exists when he moves."

`cctv_cam3.gif` is 120 frames of 600×320, each built from a 120×64 grid of 5×5 blocks. Every single frame is noise, but frame `t+1` is frame `t` shifted one block to the right. XOR a frame with its shifted predecessor and the scrolling noise cancels; averaged over all 120 frames the sign appears: **W7XK / M4HP**.

![the XOR residual averaged over 120 frames: W7XK M4HP](assets/honklocker/05-gif.png)

`scrypt("W7XKM4HP", salt="kevin", N=32768, r=8, p=1)` gives the keystream, and XORing it with the sealed blob gives the final step of the recipe.

### The script

`solve.py` does the whole chain: pull the HONK frames from the pcap, RC4 them, run the VM interpreter to invert the brain, decrypt the pond with the custom ChaCha, reduce the GIF to its motion residual, then scrypt and XOR.

```python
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
```

![solve.py 1/3: the RC4 transport and the pcap walker](assets/honklocker/07-script-1.png)

![solve.py 2/3: the VM interpreter and the inverse](assets/honklocker/08-script-2.png)

![solve.py 3/3: the ChaCha variant, the GIF residual, the scrypt step](assets/honklocker/09-script-3.png)

![solver output](assets/honklocker/06-solver.png)

The transport is a tweaked RC4, the key is hidden behind a custom VM, and the file cipher is a modified ChaCha, so CyberChef and dCode have nothing to run here: the sample has to be read and reimplemented.

## Flag

```
0xV01D{h0nk_h0nk_y0ur_s0urd0ugh_b3l0ngs_t0_th3_g33s3}
```
