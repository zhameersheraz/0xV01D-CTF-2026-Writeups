import hashlib
import json
import struct
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

HERE = Path(__file__).parent
keys = {int(epoch): bytes.fromhex(k) for epoch, k in json.loads((HERE / "keys.json").read_text()).items()}
packets = json.loads((HERE / "packets.json").read_text())

authenticated = 0
receipts = []
for p in packets:
    aad = struct.pack(">HIH", p["epoch"], p["serial"], p["fragment"])
    try:
        plain = AESGCM(keys[p["epoch"]]).decrypt(bytes.fromhex(p["nonce"]), bytes.fromhex(p["payload"]), aad)
    except Exception:
        continue
    authenticated += 1
    msg = json.loads(plain)
    if msg["message"] == "receipt":
        receipts.append((p["fragment"], msg["data"]))

print(f"packets: {len(packets)}  authenticated: {authenticated}  receipts: {len(receipts)}")
pairs = sorted(set(receipts))
print(f"unique (fragment, data) pairs: {len(pairs)}")
for fragment, data in pairs:
    print(f"  fragment {fragment:2d}  {data}")

blob = b"".join(bytes.fromhex(data) for _, data in pairs)
digest = hashlib.sha256(blob).hexdigest()
print(f"bytes: {len(blob)}  sha256: {digest}")
print(f"flag: 0xV01D{{{digest[:32]}}}")
