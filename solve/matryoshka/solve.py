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
