import os
import wave

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "challenge", "record.png")
WAV = os.path.join(HERE, "groove.wav")
SPEC = os.path.join(HERE, "spectrogram.png")

N, M = 150, 800
R0, R1 = 920.0, 220.0
CX = CY = 999.5
SR = 12000
K = N * M

im = np.array(Image.open(SRC).convert("L")).astype(np.float32)
H, W = im.shape

def sample(xs, ys):
    x0 = np.floor(xs).astype(np.int32)
    y0 = np.floor(ys).astype(np.int32)
    fx = xs - x0
    fy = ys - y0
    x0c = np.clip(x0, 0, W - 2)
    y0c = np.clip(y0, 0, H - 2)
    return (im[y0c, x0c] * (1 - fx) * (1 - fy) + im[y0c, x0c + 1] * fx * (1 - fy)
            + im[y0c + 1, x0c] * (1 - fx) * fy + im[y0c + 1, x0c + 1] * fx * fy)

i = np.arange(K, dtype=np.float64)
theta = 2 * np.pi * i / M
r_base = R0 - (R0 - R1) * i / K
offs = np.arange(-2.33, 2.331, 0.05)

d = np.zeros(K)
for s in range(0, K, 4000):
    e = min(s + 4000, K)
    r = r_base[s:e, None] + offs[None, :]
    v = sample(CX + r * np.cos(theta[s:e, None]), CY + r * np.sin(theta[s:e, None]))
    j = np.argmax(v, axis=1)
    win = np.abs(offs[None, :] - offs[j][:, None]) <= 1.6
    w = np.clip(v - 40.0, 0.0, None) * win
    sw = w.sum(axis=1)
    d[s:e] = (w * offs[None, :]).sum(axis=1) / np.maximum(sw, 1e-6)

d -= np.tile(d.reshape(N, M).mean(axis=0), N)
print(f"traced {K} marks: {N} turns x {M} marks, r {R0:.0f} -> {R1:.0f} px")
print(f"d(i): std {d.std():.3f} px, range {d.min():+.2f} .. {d.max():+.2f} px")

x = d / (np.abs(d).max() + 1e-9) * 0.9
with wave.open(WAV, "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((x * 32767).astype("<i2").tobytes())
print(f"wrote {os.path.basename(WAV)}: mono PCM, {SR} Hz, {K / SR:.1f} s")

nfft, hop = 512, 8
wnd = np.hanning(nfft)
S = np.array([np.abs(np.fft.rfft(x[k:k + nfft] * wnd)) for k in range(0, K - nfft, hop)]).T
fr = np.fft.rfftfreq(nfft, 1 / SR)
sel = (fr >= 2470) & (fr <= 3010)
S = S[sel]
med = np.median(S, axis=1, keepdims=True)
mad = np.median(np.abs(S - med), axis=1, keepdims=True) * 1.4826
Z = (S - med) / np.maximum(mad, 1e-9)

band = Z.mean(axis=0)
band = np.convolve(band, np.ones(15) / 15, mode="same")
on = np.where(band > 2.0)[0]
print(f"text band: {fr[sel][0]:.0f}-{fr[sel][-1]:.0f} Hz, active {on[0] * hop / SR:.2f}-{on[-1] * hop / SR:.2f} s")

f0 = max(on[0] - 40, 0)
f1 = min(on[-1] + 40, Z.shape[1])
Zc = Z[:, f0:f1]
img = (255 - np.clip((Zc - 2.6) / 5.0, 0, 1) * 255).astype(np.uint8)[::-1]
rows, gap = 4, 18
per = int(np.ceil(img.shape[1] / rows))
tw, th = 1860, img.shape[0] * 9
canvas = np.full((rows * th + (rows - 1) * gap, tw), 255, np.uint8)
for r in range(rows):
    chunk = img[:, r * per:(r + 1) * per]
    if chunk.shape[1] < per:
        chunk = np.pad(chunk, ((0, 0), (0, per - chunk.shape[1])), constant_values=255)
    tile = np.array(Image.fromarray(chunk).resize((tw, th), Image.BICUBIC))
    canvas[r * (th + gap):r * (th + gap) + th] = tile
Image.fromarray(canvas).save(SPEC)
print("wrote spectrogram.png")
