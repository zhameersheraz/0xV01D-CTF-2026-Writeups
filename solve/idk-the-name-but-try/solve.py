import base64
import hashlib
import struct
import sys

import pefile

M = 0xffffffff
LCG_A = 0x5851f42d4c957f2d
LCG_C = 0x14057b7ef767814f
FNV_MUL = 0x1000193


def rol(x, n):
    n &= 31
    x &= M
    return ((x << n) | (x >> (32 - n))) & M if n else x


def ror8(v, n):
    return ((v >> n) | (v << (8 - n))) & 0xff


def rol8(v, n):
    return ((v << n) | (v >> (8 - n))) & 0xff


def decrypt(ct, state):
    out = bytearray()
    for b in ct:
        state = (state * LCG_A + LCG_C) & 0xffffffffffffffff
        out.append(((state >> 56) ^ b) & 0xff)
    return bytes(out)


def fnv_last(code):
    h = 0x811c9dc5
    last = 0
    for b in code:
        last = h ^ b
        h = (last * FNV_MUL) & M
    return last


def vm_run(code, data):
    reg = [0] * 4
    pc = 0
    while True:
        op = code[pc]
        if op == 0x10:
            reg[code[pc + 1]] = struct.unpack_from("<I", code, pc + 2)[0]; pc += 6
        elif op == 0x11:
            reg[code[pc + 1]] = 4; pc += 2
        elif op == 0x12:
            a, b = code[pc + 1], code[pc + 2]
            reg[a] ^= data[reg[b]] if reg[b] <= 3 else 0; pc += 3
        elif op == 0x13:
            a, b = code[pc + 1], code[pc + 2]
            reg[a] = (reg[a] + reg[b]) & M; pc += 3
        elif op == 0x14:
            a, b = code[pc + 1], code[pc + 2]
            reg[a] ^= reg[b]; pc += 3
        elif op == 0x15:
            a = code[pc + 1]
            reg[a] = (reg[a] * struct.unpack_from("<I", code, pc + 2)[0]) & M; pc += 6
        elif op == 0x16:
            a = code[pc + 1]
            reg[a] = rol(reg[a], code[pc + 2]); pc += 3
        elif op == 0x17:
            a = code[pc + 1]
            reg[a] ^= struct.unpack_from("<I", code, pc + 2)[0]; pc += 6
        elif op == 0x18:
            pc += 3 + struct.unpack_from("<h", code, pc + 1)[0]
        elif op == 0x19:
            a = code[pc + 1]
            rel = struct.unpack_from("<h", code, pc + 2)[0]
            pc += 4
            if reg[a] == 0:
                pc += rel
        elif op == 0x1a:
            reg[code[pc + 1]] = (reg[code[pc + 1]] - 1) & M; pc += 2
        elif op == 0x1b:
            return reg[code[pc + 1]]


def main(path):
    pe = pefile.PE(path)
    raw = open(path, "rb").read()

    def rd(rva, n):
        for s in pe.sections:
            if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
                off = rva - s.VirtualAddress
                return s.get_data()[off:off + n]
        raise ValueError(hex(rva))

    print("file      :", path.split("/")[-1], len(raw), "bytes")
    print("sha256    :", hashlib.sha256(raw).hexdigest())

    table = rd(0x6180, 32)
    key16 = rd(0x6160, 16)
    print("table     :", table.hex())
    print("zz_lattice:", key16.hex())

    head = bytes(((29 * i + 0x13) & 0xff) ^ table[i] ^ 0xa7 for i in range(32))
    flag = head + b"te}"
    print("head      :", head.decode())
    print("flag      :", flag.decode())

    code = decrypt(rd(0x5ce0, 0x58), 0xa1b2c3d4e5f60718)
    print("vm blob   : 0x58 bytes, fnv", hex(fnv_last(code)), "(want 0x4cb181f7)")
    magic = 0x13579bdf
    ebp = vm_run(code, struct.pack("<I", magic))
    print("H(magic)  :", hex(ebp))

    buf = flag + b"\0" * (64 - len(flag))
    k = bytearray()
    k.append((ror8((ebp & 0xff) ^ buf[0] ^ 0x46, 3) + 3) & 0xff)
    for i in range(1, 64):
        v = key16[i & 15] ^ buf[i] ^ ((0x24 + 0x1d * (i - 1)) & 0xff)
        v ^= (magic >> (8 * (i & 3))) & 0xff
        v ^= (ebp >> (8 * (i & 3))) & 0xff
        k.append((ror8(v & 0xff, 3) + 0x0e + 0x0b * (i - 1)) & 0xff)
    blob = struct.pack("<I", magic) + bytes([len(flag)]) + bytes(k)
    tr = base64.b64encode(blob).decode()
    print("blob      :", blob[:5].hex(), "+", len(blob) - 5, "bytes")
    print("K[0:32]   :", blob[5:37].hex())
    print("K[32:64]  :", blob[37:69].hex())
    print("transcript:", tr)

    back = bytearray(64)
    back[0] = (rol8((k[0] - 3) & 0xff, 3) ^ (ebp & 0xff) ^ 0x46) & 0xff
    for i in range(1, 64):
        v = rol8((k[i] - 0x0e - 0x0b * (i - 1)) & 0xff, 3) ^ key16[i & 15]
        v ^= (0x24 + 0x1d * (i - 1)) & 0xff
        v ^= (magic >> (8 * (i & 3))) & 0xff
        v ^= (ebp >> (8 * (i & 3))) & 0xff
        back[i] = v & 0xff
    print("decoded   :", bytes(back[:len(flag)]).decode(), "| tail zeros:", not any(back[len(flag):]))

    ptrs = [struct.unpack("<Q", rd(0x60a0 + 8 * i, 8))[0] for i in range(24)]
    decoys = []
    for p in ptrs:
        rva = p - pe.OPTIONAL_HEADER.ImageBase
        s = rd(rva, 64).split(b"\0")[0].decode()
        decoys.append(s)
    print("decoys    :", len(decoys), "e.g.", decoys[0], "|", decoys[-1])
    print("in decoys :", flag.decode() in decoys)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "idk.exe")
