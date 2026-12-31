# The Silent Frequency

**Category:** Misc · **Points:** 100 · **Author:** 0xZeus · 156 solves

A 1024x1024 PNG of ocean waves that is only an image in the pixel domain. The blue channel's Fourier magnitude carries a straight text block and a curved ring: the block says to unwrap the right half of the spectrum, and the unwrapped ring says where the payload is. Two thin rings, one in R and one in G, carry 768 bits by comparing the magnitude at r-2 with r+2. G's 32 bytes are an AES-256 key, R's 64 bytes are nonce, ciphertext and tag.

## Challenge

> I was working on a small experiment to study the behavior of ocean waves. At first, the image looked perfectly normal, but something unusual appeared when I stopped looking at the colors and started examining the frequencies.
>
> I left my findings somewhere beneath the surface. You'll have to look a little deeper to find them.
>
> Files Download link : https://gofile.io/d/PRHSv5ir

![the Silent Frequency challenge dialog](assets/the-silent-frequency/01-challenge.png)

Handout: `Silent_frequency.zip` (1,183,220 bytes, SHA-256 `d6dbf2b4678430084d1eca917fb714494523996c9ab70dc3cb52f3754fd6537f`) with a single file, `beneath_the_surface.png` (1024x1024 RGB, 1,182,839 bytes, SHA-256 `38ab69a6aee368cb825cefbc2ab6739ba0d73fe1bebd02e959251db84b9a9fd6`). The PNG holds only IHDR, 19 IDAT chunks and IEND: no metadata, no text chunks, nothing after IEND. The submit box asks for the `0xV01D{...}` form.

![the handout, 1024x1024 RGB](assets/the-silent-frequency/02-beneath-the-surface.png)

## Solution

### The blue channel's spectrum

The pixel LSBs are flat noise and the file has no metadata or trailer, so the frequencies the text mentions are the only place left. A 2D FFT of each channel, shifted so DC sits at (512, 512), leaves R and G looking like ordinary ocean spectra, while B has two extra things: a straight text block just above and below the centre, and a wide ring of text between radius 240 and 455.

![log magnitude of the blue channel FFT](assets/the-silent-frequency/03-spectrum-b.png)

The block is drawn twice because the Fourier magnitude is centrosymmetric (F(-u,-v) is the conjugate of F(u,v)): the copy below the centre is the same block rotated 180 degrees. Zoomed in, it reads:

![the hint block in the blue spectrum](assets/the-silent-frequency/04-hint.png)

```
THE TIDE IS CURVED
B: UNWRAP THE RIGHT HALF
r=240..455  /  angle=-pi/2..pi/2
ANGLE LEFT TO RIGHT; RADIUS DOWN
DC ORIGIN / Y DOWN / LOG MAGNITUDE
```

That is a sampling recipe: take the right half-plane of the B spectrum, angle from -pi/2 (top) to +pi/2 (bottom) across the columns, radius from 240 (top row) to 455 (bottom row) down the rows. In those coordinates the curved ring straightens into a paragraph.

### The unwrapped ring

![the unwrapped right half of the blue spectrum](assets/the-silent-frequency/05-unwrapped.png)

```
THE SECOND SPECTRUM
R: r=420, n=512 | G: r=300, n=256
i=0..n-1; theta=pi*(i+0.5)/n
x=round(q*cos(theta)); y=round(q*sin(theta))
q=r-2 vs r+2; INNER>OUTER = 1
DC ORIGIN / Y DOWN / MAGNITUDE / MSB FIRST
AES-256-GCM: G IS KEY
R = NONCE(12) || CT || TAG(16)
AAD: NONE / STRIP NUL PADDING
```

B was only the signpost. The payload sits in the other two channels: for each i, compare the magnitude at radius r-2 with the magnitude at r+2 on the ray theta_i over the bottom half-plane (theta from 0 to pi with y down); if the inner sample is larger the bit is 1, and the bits are packed MSB first. R at r=420 gives 512 bits, G at r=300 gives 256.

![how the second spectrum is read: two rings, one bit per angle, then AES-256-GCM](assets/the-silent-frequency/06-scheme.png)

The rings are real amplitude bumps in the spectra. In R, the mean magnitude at r=420-2 and r=420+2 is about 1836 and 2409 against a background near 600, while R at r=300 is plain background. In G, the bump is at r=300-2 and r=300+2 (1827 and 1677 against about 880), and G at r=420 is flat. No sample is ambiguous: abs(log(inner/outer)) is above 2 at all 768 angles, so raw and log magnitude give the same bits. The top and left halves of each spectrum are mirror copies of the same rings, which is why the hint only asks for the bottom half.

### Opening it

The 64 bytes from R split as a 12-byte nonce, a 36-byte ciphertext and a 16-byte tag; the 32 bytes from G are the AES-256 key:

```
key   = 1a0df0c4590cc58d43bc13b438ca0f4e5ea397bbb6ee33fcac707cddafd37652
nonce = b909162110342cb1a9515d0c
ct    = 852299ad21556f759c32228517465462aa8f61ab93dc335716f2bc03a57d3a1193764b77
tag   = 4fa60a1650602a550efa888a3abd60b0
```

With AAD empty the GCM tag verifies, and the plaintext is 36 bytes: the 34-character flag followed by two NUL bytes from the block padding. The last step is one standard primitive, so CyberChef can do it in the browser (AES Decrypt, mode GCM, key, IV, ciphertext and tag in hex); the FFT, the polar unwrap and the 768 ring bits need the script.

![CyberChef: AES-256-GCM with the key from G and nonce, ciphertext, tag from R](assets/the-silent-frequency/07-cyberchef.png)

### The script

`solve.py` is the whole chain: FFT each channel, save the unwrapped B strip, pull the two rings, split the R blob and open it with AESGCM. It needs numpy, Pillow and the `cryptography` package.

```python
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
```

![solve.py with each block labelled](assets/the-silent-frequency/08-script.png)

![the solver run: ring bytes, key, flag](assets/the-silent-frequency/09-run.png)

## Flag

```
0xV01D{b3l0w_th3_v1s1bl3_5p3ctrum}
```
