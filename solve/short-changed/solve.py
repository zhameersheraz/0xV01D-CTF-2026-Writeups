#!/usr/bin/env python3
"""
Short Changed -- forge the Mint Master's seal.

The Mint signs with ECDSA on P-256 but draws every nonce from 240 bits, so the
top 16 bits of k are always zero:

    s = k^-1 (z + r d)  =>  k = s^-1 z + s^-1 r d  (mod n),   0 < k < 2^240

That is a Hidden Number Problem. With m signatures (t_i = r_i s_i^-1, u_i = z_i s_i^-1)
build the integer lattice with rows

    n^2 * e_i                (i = 1..m)
    (t_1 n, ..., t_m n, B, 0)        B  = 2^240
    (u_1 n, ..., u_m n, 0, B n)

The vector  (k_1 n, ..., k_m n, d B, B n)  lies in it and is far shorter than
anything else, so LLL returns it and d = v[-2] / B (mod n).

Usage:
    python3 solve.py HOST PORT                     # collect, attack, mint
    python3 solve.py HOST PORT --sigs sigs.json   # reuse saved signatures
"""
import argparse
import json
import os
import random
import re
import socket
import sys

# ---------------------------------------------------------------- P-256 (from ec.py)
p = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
a = p - 3
b = 0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604b
Gx = 0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296
Gy = 0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5
n = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
G = (Gx, Gy)
B = 1 << 240
PRIV = b"MINT crown-jewel-of-the-void -> bearer"


def add(P, Q):
    if P is None:
        return Q
    if Q is None:
        return P
    (x1, y1), (x2, y2) = P, Q
    if x1 == x2 and (y1 + y2) % p == 0:
        return None
    if P == Q:
        lam = (3 * x1 * x1 + a) * pow(2 * y1, -1, p) % p
    else:
        lam = (y2 - y1) * pow(x2 - x1, -1, p) % p
    x3 = (lam * lam - x1 - x2) % p
    return (x3, (lam * (x1 - x3) - y1) % p)


def mul(k, P):
    R = None
    while k:
        if k & 1:
            R = add(R, P)
        P = add(P, P)
        k >>= 1
    return R


def hti(msg):
    import hashlib
    return int.from_bytes(hashlib.sha256(msg).digest(), "big")


def sign(z, d, k):
    r = mul(k, G)[0] % n
    s = pow(k, -1, n) * (z + r * d) % n
    return r, s


def verify(z, r, s, Q):
    if not (0 < r < n and 0 < s < n):
        return False
    w = pow(s, -1, n)
    X = add(mul(z * w % n, G), mul(r * w % n, Q))
    return X is not None and X[0] % n == r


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

    def close(self):
        try:
            self.s.close()
        except OSError:
            pass


def parse_banner(text):
    qx = int(re.search(r"pubkey_x\s*=\s*([0-9a-f]+)", text).group(1), 16)
    qy = int(re.search(r"pubkey_y\s*=\s*([0-9a-f]+)", text).group(1), 16)
    nb = int(re.search(r"nonce_bits\s*=\s*(\d+)", text).group(1))
    return (qx, qy), nb


def collect(host, port, m):
    """Collect m signatures and keep the connection open, sitting at the menu prompt."""
    d = Desk(host, port)
    banner = d.read_until(b"> ").decode()
    Q, nb = parse_banner(banner)
    print("[*] pubkey   x = %064x" % Q[0])
    print("[*] nonce_bits = %d  ->  k < 2^%d" % (nb, nb))
    sigs = []
    for i in range(m):
        msg = ("mint %d" % i).encode()
        d.send(b"1\n")
        d.read_until(b"authorization (hex): ")
        d.send(msg.hex().encode() + b"\n")
        chunk = d.read_until(b"> ").decode()
        r = int(re.search(r"r = ([0-9a-f]+)", chunk).group(1), 16)
        s = int(re.search(r"s = ([0-9a-f]+)", chunk).group(1), 16)
        sigs.append({"msg": msg.hex(), "z": hti(msg), "r": r, "s": s})
        if (i + 1) % 10 == 0 or i + 1 == m:
            print("[*] collected %d/%d signatures" % (i + 1, m))
    return d, Q, sigs


# ---------------------------------------------------------------- lattice attack
def recover_d(sigs, Q, n=n, B=B):
    from fpylll import IntegerMatrix, LLL, BKZ

    m = len(sigs)
    dim = m + 2
    A = IntegerMatrix(dim, dim)
    for i in range(m):
        A[i, i] = n * n
    for i, sg in enumerate(sigs):
        si = pow(sg["s"], -1, n)
        A[m, i] = (sg["r"] * si % n) * n
        A[m + 1, i] = (sg["z"] * si % n) * n
    A[m, m] = B
    A[m + 1, dim - 1] = B * n

    def scan():
        for i in range(dim):
            c = A[i, dim - 1]
            if c == 0 or c % (B * n) != 0:
                continue
            v = A[i, dim - 2]
            if v % B != 0:
                continue
            for d in ((v // B) % n, (-v // B) % n):
                if d and mul(d, G) == Q:
                    return d
        return None

    import time
    t0 = time.time()
    print("[*] LLL on a %d-dimensional lattice..." % dim)
    LLL.reduction(A)
    d = scan()
    print("[*] LLL finished in %.1f s, key %s" % (time.time() - t0, "found" if d else "not found"))
    if d is None:
        t0 = time.time()
        print("[*] running BKZ-20...")
        try:
            BKZ.reduction(A, BKZ.Param(block_size=20, max_loops=8))
        except Exception as exc:
            print("[!] BKZ failed (%s), trying proved LLL in mpfr" % exc)
            LLL.reduction(A, method="proved", float_type="mpfr", precision=200)
        d = scan()
        print("[*] BKZ finished in %.1f s, key %s" % (time.time() - t0, "found" if d else "not found"))
    return d


def mint(desk, r, s):
    desk.send(b"2\n")
    desk.read_until(b"r (hex): ")
    desk.send(("%064x" % r).encode() + b"\n")
    desk.read_until(b"s (hex): ")
    desk.send(("%064x" % s).encode() + b"\n")
    return desk.read_until(b"> ").decode()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("host")
    ap.add_argument("port", type=int)
    ap.add_argument("--m", type=int, default=140, help="signatures to collect (default 140)")
    ap.add_argument("--sigs", default="sigs.json", help="where signatures are saved/reused")
    ap.add_argument("--no-submit", action="store_true")
    args = ap.parse_args()

    desk = None
    saved = None
    if os.path.exists(args.sigs):
        saved = json.load(open(args.sigs))
    if saved is not None and len(saved["sigs"]) >= args.m:
        Q = (saved["Qx"], saved["Qy"])
        sigs = [{"z": sg["z"], "r": sg["r"], "s": sg["s"]} for sg in saved["sigs"]]
        print("[*] loaded %d signatures from %s" % (len(sigs), args.sigs))
    else:
        desk, Q, sigs = collect(args.host, args.port, args.m)
        json.dump({"Qx": Q[0], "Qy": Q[1], "sigs": sigs}, open(args.sigs, "w"))
        print("[*] saved %s" % args.sigs)

    # sanity: every signature must verify against the published key
    ok = all(verify(sg["z"], sg["r"], sg["s"], Q) for sg in sigs)
    print("[*] signatures verify against Q: %s" % ok)

    d = recover_d(sigs, Q)
    if d is None:
        print("[-] key not recovered; collect more signatures (--m 170) and retry")
        sys.exit(1)
    print("[+] private key d = %064x" % d)

    # every recovered nonce must be short
    short = all((pow(sg["s"], -1, n) * (sg["z"] + sg["r"] * d)) % n < B for sg in sigs)
    print("[+] all nonces < 2^240: %s" % short)

    z = hti(PRIV)
    while True:
        k = random.randrange(1, n)
        r, s = sign(z, d, k)
        if r and s:
            break
    print("[+] forged r = %064x" % r)
    print("[+] forged s = %064x" % s)
    print("[+] self-check verify(PRIV, r, s, Q) = %s" % verify(z, r, s, Q))
    if args.no_submit:
        return

    out = None
    if desk is not None:
        try:
            out = mint(desk, r, s)
        except (EOFError, OSError, socket.timeout):
            print("[*] the kept-open connection timed out, reconnecting...")
            out = None
    if out is None:
        desk = Desk(args.host, args.port)
        banner = desk.read_until(b"> ").decode()
        Q2, _ = parse_banner(banner)
        if Q2 != Q:
            print("[-] the instance restarted: key changed, rerun without --sigs")
            sys.exit(1)
        out = mint(desk, r, s)
    print(out)


if __name__ == "__main__":
    main()
