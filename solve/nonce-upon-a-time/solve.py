#!/usr/bin/env python3
"""
Nonce Upon a Time -- forge the Royal Seal.

The Sealer runs AES-GCM with one fixed 96-bit nonce for every decree, so every
seal reuses the same J0, the same keystream and the same tag mask E_K(J0).
For two equal-length decrees the AAD and length blocks cancel:

    T1 ^ T2 = (C1 ^ C2) * H^2      in GF(2^128)

    H = sqrt((T1 ^ T2) / (C1 ^ C2))     (unique square root, x -> x^2 is a bijection)
    E = T1 ^ GHASH_H(AAD, C1, L)

With H and E any ciphertext can be tagged: take the keystream from a known seal,
C* = P* ^ keystream, tag* = E ^ GHASH_H(AAD, C*, L*).

Usage: python3 solve.py HOST PORT
"""
import argparse
import re
import socket
import sys

R = 0xE1000000000000000000000000000000  # x^128 + x^7 + x^2 + x + 1, low part
ONE = 1 << 127                           # GCM bit order: MSB is the coefficient of x^0


# ---------------------------------------------------------------- GF(2^128) and GHASH
def gf_mul(x, y):
    z, v = 0, x
    for i in range(128):
        if (y >> (127 - i)) & 1:
            z ^= v
        if v & 1:
            v = (v >> 1) ^ R
        else:
            v >>= 1
    return z


def gf_pow(x, e):
    r = ONE
    while e:
        if e & 1:
            r = gf_mul(r, x)
        x = gf_mul(x, x)
        e >>= 1
    return r


def gf_inv(x):
    return gf_pow(x, (1 << 128) - 2)


def gf_sqrt(x):
    return gf_pow(x, 1 << 127)


def _blocks(data):
    return [int.from_bytes(data[i:i + 16].ljust(16, b"\0"), "big") for i in range(0, len(data), 16)]


def ghash(H, aad, ct):
    y = 0
    for b in _blocks(aad) + _blocks(ct):
        y = gf_mul(y ^ b, H)
    length = ((len(aad) * 8) << 64) | (len(ct) * 8)
    return gf_mul(y ^ length, H)


# ---------------------------------------------------------------- socket client
class Desk:
    def __init__(self, host, port, timeout=30):
        self.s = socket.create_connection((host, port), timeout=timeout)
        self.buf = b""

    def read_until(self, token, timeout=30):
        self.s.settimeout(timeout)
        while token not in self.buf:
            chunk = self.s.recv(4096)
            if not chunk:
                raise EOFError("server closed the line")
            self.buf += chunk
        i = self.buf.index(token) + len(token)
        out, self.buf = self.buf[:i], self.buf[i:]
        return out

    def send(self, data):
        self.s.sendall(data)


def parse_banner(text):
    nonce = bytes.fromhex(re.search(r"nonce\s*=\s*([0-9a-f]+)", text).group(1))
    aad = re.search(r"aad\s*=\s*(\S+)", text).group(1).encode()
    forbidden = bytes.fromhex(re.search(r"forbidden\s*=\s*([0-9a-f]+)", text).group(1))
    return nonce, aad, forbidden


def seal(desk, pt):
    desk.send(b"1\n")
    desk.read_until(b"decree (hex): ")
    desk.send(pt.hex().encode() + b"\n")
    chunk = desk.read_until(b"> ").decode()
    ct = bytes.fromhex(re.search(r"ciphertext = ([0-9a-f]+)", chunk).group(1))
    tag = bytes.fromhex(re.search(r"tag\s*=\s*([0-9a-f]+)", chunk).group(1))
    return ct, tag


def redeem(desk, ct, tag):
    desk.send(b"2\n")
    desk.read_until(b"ciphertext (hex): ")
    desk.send(ct.hex().encode() + b"\n")
    desk.read_until(b"tag (hex): ")
    desk.send(tag.hex().encode() + b"\n")
    return desk.read_until(b"> ").decode()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("host")
    ap.add_argument("port", type=int)
    args = ap.parse_args()

    desk = Desk(args.host, args.port)
    banner = desk.read_until(b"> ").decode()
    nonce, aad, priv = parse_banner(banner)
    print("[*] nonce     = %s" % nonce.hex())
    print("[*] aad       = %r" % aad)
    print("[*] forbidden = %r" % priv)

    # two equal-length (one block) decrees: the AAD and length blocks cancel
    p1 = b"decree-one-00001"
    p2 = b"decree-two-00002"
    c1, t1 = seal(desk, p1)
    c2, t2 = seal(desk, p2)
    print("[*] seal 1: ct=%s tag=%s" % (c1.hex(), t1.hex()))
    print("[*] seal 2: ct=%s tag=%s" % (c2.hex(), t2.hex()))

    dc = int.from_bytes(c1, "big") ^ int.from_bytes(c2, "big")
    dt = int.from_bytes(t1, "big") ^ int.from_bytes(t2, "big")
    H2 = gf_mul(dt, gf_inv(dc))
    H = gf_sqrt(H2)
    print("[+] H  = %032x" % H)

    e1 = int.from_bytes(t1, "big") ^ ghash(H, aad, c1)
    e2 = int.from_bytes(t2, "big") ^ ghash(H, aad, c2)
    print("[+] E_K(J0) from seal 1 = %032x" % e1)
    print("[+] E_K(J0) from seal 2 = %032x" % e2)
    print("[+] both agree: %s" % (e1 == e2))

    # keystream from a known longer decree
    p3 = b"a-benign-decree-of-the-royal-court-000000000000"
    c3, t3 = seal(desk, p3)
    ks = bytes(a ^ b for a, b in zip(c3, p3))
    print("[*] keystream check: tag of seal 3 %s" % ("ok" if (int.from_bytes(t3, "big") ^ ghash(H, aad, c3)) == e1 else "MISMATCH"))

    # forge the forbidden decree
    c_forge = bytes(a ^ b for a, b in zip(priv, ks))
    tag_forge = (e1 ^ ghash(H, aad, c_forge)).to_bytes(16, "big")
    print("[+] forged ct  = %s" % c_forge.hex())
    print("[+] forged tag = %s" % tag_forge.hex())

    out = redeem(desk, c_forge, tag_forge)
    print(out)


if __name__ == "__main__":
    main()
