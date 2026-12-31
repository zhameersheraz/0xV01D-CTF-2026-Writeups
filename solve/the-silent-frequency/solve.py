import sys

import numpy as np
from PIL import Image
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

src = sys.argv[1] if len(sys.argv) > 1 else "beneath_the_surface.png"
rgb = np.array(Image.open(src).convert("RGB")).astype(np.float64)
h, w = rgb.shape[:2]
cy, cx = h // 2, w // 2


def spectrum(ch):
    return np.abs(np.fft.fftshift(np.fft.fft2(rgb[:, :, ch])))


def sample(mag, r, theta):
    x = int(round(cx + r * np.cos(theta)))
    y = int(round(cy + r * np.sin(theta)))
    return mag[y, x]


def unwrap(mag, r0, r1, width, height):
    ang = np.linspace(-np.pi / 2, np.pi / 2, width)
    rad = np.linspace(r0, r1, height)
    xs = cx + rad[:, None] * np.cos(ang)[None, :]
    ys = cy + rad[:, None] * np.sin(ang)[None, :]
    x0 = np.clip(np.floor(xs).astype(int), 0, w - 2)
    y0 = np.clip(np.floor(ys).astype(int), 0, h - 2)
    fx, fy = xs - x0, ys - y0
    top = mag[y0, x0] * (1 - fx) + mag[y0, x0 + 1] * fx
    bot = mag[y0 + 1, x0] * (1 - fx) + mag[y0 + 1, x0 + 1] * fx
    return top * (1 - fy) + bot * fy


def ring_bits(mag, r, n):
    bits = []
    for i in range(n):
        theta = np.pi * (i + 0.5) / n
        bits.append(int(sample(mag, r - 2, theta) > sample(mag, r + 2, theta)))
    return bits


def pack(bits):
    out = bytearray()
    for i in range(0, len(bits), 8):
        byte = 0
        for bit in bits[i:i + 8]:
            byte = byte << 1 | bit
        out.append(byte)
    return bytes(out)


r_mag, g_mag, b_mag = (spectrum(c) for c in range(3))

strip = unwrap(np.log1p(b_mag), 240, 455, 1600, 430)
lo, hi = np.percentile(strip, [1, 99])
Image.fromarray(np.clip((strip - lo) / (hi - lo) * 255, 0, 255).astype(np.uint8)).save("unwrap_B.png")

blob = pack(ring_bits(r_mag, 420, 512))
key = pack(ring_bits(g_mag, 300, 256))
nonce, ct, tag = blob[:12], blob[12:-16], blob[-16:]
flag = AESGCM(key).decrypt(nonce, ct + tag, None).rstrip(b"\x00").decode()

print("R ring  r=420 n=512 ->", len(blob), "bytes: nonce(12) || ct(36) || tag(16)")
print("  nonce:", nonce.hex())
print("  ct   :", ct.hex())
print("  tag  :", tag.hex())
print("G ring  r=300 n=256 -> key:", key.hex())
print("flag  :", flag)
