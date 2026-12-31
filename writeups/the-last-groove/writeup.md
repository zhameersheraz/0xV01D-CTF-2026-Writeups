# The Last Groove

**Category:** Misc · **Difficulty:** Medium · **Points:** 455 · **Author:** 0x4sh · 30 solves

A 2000×2000 picture of a vinyl record, a liner note with the spiral's geometry, and no turntable. The groove line wobbles in and out by a fraction of a pixel at each of 120,000 marks; played back at 12 kHz that wobble is ten seconds of audio, and its spectrogram spells the flag.

## Challenge

> An old vinyl record was recovered from a silent room. No turntable survived, but the groove did.
>
> You are given record.png (the recovered disc) and liner_notes.txt (the only surviving technical label note). The message was never meant for ears, but for someone who can read what the groove remembers.
>
> Goal: Recover what the groove remembers.
> Flag format: 0xV01D{...}

Handout: `challenge.rar` (2,732,195 bytes, SHA-256 `bd3e897d6442505ab38fc3ead934dc559c21fed62a7c633a75770acfaddaef93`) with `README.md`, `liner_notes.txt` (853 bytes, SHA-256 `dc0d0e24fed5b7707349cc19683187e5c7271cce62c1ab8eb218fcad8d107899`) and `record.png` (2,847,909 bytes, 2000×2000 RGB, 2,275 distinct colours, SHA-256 `31d818dcc8f23ba22fde3dfe8ec4564bee284b26c035f80e57fd80628e269d6a`).

![The Last Groove challenge dialog](assets/the-last-groove/01-challenge.png)

The liner notes give the geometry:

```
one groove, one spiral, outside in.
one hundred fifty turns around the silence.

the arm starts at radius 920 and ends at 220 (pixels, from center).
each turn leaves eight hundred small marks.
one hundred twenty thousand marks in all.

for each mark i = 0 .. N*M-1:
  theta(i)  = 2*pi * i / M
  r_base(i) = R0 - (R0 - R1) * i / (N*M)
  r(i)      = r_base(i) + d(i)

where N=150 turns, M=800 marks/turn, R0=920, R1=220.
...
d(i) is the radial displacement of the groove.
it is the signal.

playback:
  mono PCM, 12000 samples/second
  10.0 seconds

the song was never meant for ears.
```

120,000 marks at 12,000 samples per second is exactly 10.0 seconds, so `d(i)` is the PCM waveform.

## Solution

**The disc is the data.** `record.png` is a rendered record: background, red label, and 150 turns of a spiral groove drawn as a bright ridge with a dark wall on each side. The centre is continuous (1000, 1000) in a 2000×2000 scan, which is pixel-index (999.5, 999.5): that half pixel matters. Tracing from (1000, 1000) adds a ±0.7 px once-per-turn sinusoid to the signal that is not in the audio; from (999.5, 999.5) it disappears.

![record.png with the spiral's outer and inner circles, a zoom on the grooves, and the geometry](assets/the-last-groove/02-record.png)

**Tracing the groove.** For every mark `i` the notes give the angle `theta(i)` and the base radius `r_base(i)`. Sampling brightness along the radial line at `theta(i)` from `r_base − 2.33` to `r_base + 2.33` px (half the 4.667 px gap to the next turn), the groove shows up as one bright ridge with a dark wall at ±1.35 px. The ridge centre is the centroid of `(v − 40)+` within ±1.6 px of the brightest sample, and `d(i)` is its offset from `r_base(i)`.

The ridge is an anti-aliased line, so its peak brightness depends on its direction against the pixel grid (≈195-225 on the axes, ≈134 on diagonals); the centroid uses the whole bump, not the peak value, so that does not leak into `d(i)`.

![A: brightness along the +x axis with the r_base marks; B: the averaged groove profile and the formulas](assets/the-last-groove/03-trace.png)

**Turn wobble.** Averaged over the 150 turns at each of the 800 phases, the trace has a small residual that repeats identically in every turn (a 30 Hz, 0.27 px wobble, phase-locked to the spiral, a rendering/scan artefact, not audio). Subtracting the 800-sample turn average leaves `d(i)` with std 0.18 px and range −1.78 … +1.43 px. It is far from the band the message uses, so it changes nothing downstream.

**Playback.** `d(i)` scaled to ±0.9 and written as 16-bit mono PCM at 12 kHz is `groove.wav`: 120,000 samples, 10.0 s. Played aloud it is noise with a strange buzzing passage in the middle.

![waveform and full-band spectrogram: the message sits at 2.5-3.0 kHz, 1.50-8.37 s](assets/the-last-groove/04-spectrogram.png)

**Reading the spectrogram.** A 512-sample Hann STFT (hop 8), with every frequency bin z-scored against its own median and MAD over time, shows two things:

- The power in **2500-3000 Hz** is ~12× the baseline between **1.50 s and 8.37 s**; everywhere else, and every other band, is flat noise.
- Inside that window the tones draw text. Each glyph is a 3×5 dot-matrix of short tone bursts (~25-35 ms each); the underscore sits on a sixth row below the baseline. 38 glyphs over 6.88 s, read left to right in four rows:

```
0xV01D{th3
_gr00v3_r3
m3mb3rs_t
h1s_s0ng}
```

The `1` in `th1s` is a digit: a single vertical stroke with a top-left dot, the same leet as `th3`, `gr00v3`, `r3m3mb3rs` and `s0ng` (and the same wording as the loom's flag).

![the enlarged spectrogram text in four rows, with the decoded flag](assets/the-last-groove/05-text.png)

The groove has to be traced along the spiral before there is any audio at all. Once `groove.wav` exists, any spectrogram viewer (Audacity, Sonic Visualiser) shows the same text; the render here is numpy and PIL only.

### The script

`solve.py` traces all 120,000 marks into `d(i)`, removes the turn wobble, writes `groove.wav`, then computes the STFT, finds the active band and window, and saves the enlarged spectrogram as `spectrogram.png`.

```python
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
```

![solve.py with each block labelled](assets/the-last-groove/06-script.png)

![rendered transcript: solve.py traces 120,000 marks, writes groove.wav, finds the 2.5-3.0 kHz text band and writes spectrogram.png](assets/the-last-groove/07-solver.png)

## Flag

```
0xV01D{th3_gr00v3_r3m3mb3rs_th1s_s0ng}
```

The flag is read by eye from the spectrogram (05); the one glyph worth a second look is the `1` in `th1s`, a digit, not a letter.
