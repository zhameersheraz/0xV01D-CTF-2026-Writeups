# Matryoshka

**Category:** Forensics · **Difficulty:** Medium · **Points:** 58 · **Author:** 0xV01D · 225 solves

A 640×400 banner that is more than a banner. The pixels carry a note, the end of the file carries an archive, and the archive carries the flag.

## First submit

I sent `0xV01D{p33l_th3_l4y3rs_0n3_by_0n3}` first, out of habit from the other challenges, and the platform answered `Flag rejected. Case remains open.` The dialog says `Flag format: V01D{...}` and the archive's `flag.txt` already holds the exact string, with no `0x` prefix. Submitted as `V01D{p33l_th3_l4y3rs_0n3_by_0n3}`, it went through.

![first submit rejected: this flag has no 0x prefix](assets/matryoshka/07-rejected.png)

## Challenge

> The void stares back, and it's hiding something.
> A harmless little banner, but every doll has a smaller one inside.
> Look into the pixels.
>
> Flag format: V01D{...}

Handout: `Matryoshka.png` (640×400 RGB, 40,949 bytes, SHA-256 `f0afc3e8b55d147f3387cb4b0c25595145efcba382d7cd0749478798f3553fce`).

![the Matryoshka challenge dialog](assets/matryoshka/01-challenge.png)

![Matryoshka.png - the harmless little banner](assets/matryoshka/02-banner.png)

## Solution

**Doll 1: the pixels.** The PNG has one image, three chunks (IHDR, IDAT, IEND) and no metadata. The lowest bit of every RGB byte, read row by row and packed 8 bits to a byte, starts with a plain ASCII note:

![LSB of every RGB byte -> the note](assets/matryoshka/03-lsb.png)

**Online check.** Aperi'Solve runs zsteg / binwalk / exiftool / pcrT on the uploaded image in the browser. It confirms the trailer ("226 bytes of extra data after image end (IEND), offset = 0x9f13"), prints the first bytes of it (`b'KP\x03\x04...'`, the zip magic with `PK` swapped to `KP`) and even lists the zip key as a common password it guessed from the file:

![Aperi'Solve on Matryoshka.png](assets/matryoshka/04-aperisolve.png)

**Doll 2: the archive.** Carve everything after IEND (226 bytes), swap `KP` back to `PK` (it is just the four zip signatures that were flipped: local header, data descriptor, central directory, end of central directory), and unzip it with the key from the pixels, `d33p3r_th4n_1t_l00ks`. It contains a single `flag.txt`.

### The script

Everything above is one small `solve.py`: walk the PNG chunks, read the lowest bit of every RGB byte, take the key out of the note, swap `KP` back to `PK` and open the archive with it.

```python
import io
import struct
import sys
import zipfile

from PIL import Image

src = sys.argv[1] if len(sys.argv) > 1 else "Matryoshka.png"
data = open(src, "rb").read()

off = 8
while True:
    ln, typ = struct.unpack(">I4s", data[off:off + 8])
    off += 12 + ln
    if typ == b"IEND":
        break
trailer = data[off:]
print("trailer:", len(trailer), "bytes after IEND, starts with", trailer[:4])

px = Image.open(src).convert("RGB").tobytes()
bits = [b & 1 for b in px]
note = bytearray()
for i in range(0, len(bits) - 7, 8):
    v = 0
    for b in bits[i:i + 8]:
        v = (v << 1) | b
    if v == 0:
        break
    note.append(v)
note = note.decode()
print("note   :", note)

key = note.split("zip key:")[1].split("::")[0].strip()
fixed = trailer.replace(b"KP", b"PK")
with zipfile.ZipFile(io.BytesIO(fixed)) as z:
    name = z.namelist()[0]
    flag = z.read(name, pwd=key.encode()).decode().strip()
print("flag   :", flag)
```

![solve.py with each block labelled](assets/matryoshka/05-script.png)

![solver output](assets/matryoshka/06-solver.png)

## Flag

```
V01D{p33l_th3_l4y3rs_0n3_by_0n3}
```
