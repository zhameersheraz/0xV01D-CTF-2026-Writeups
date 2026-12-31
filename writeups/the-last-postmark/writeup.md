# The Last Postmark

**Category:** Crypto · **Difficulty:** Hard · **Points:** 299 · **Author:** 0xCicada · 135 solves

390 satellite-modem packets across ten rotated AES-256-GCM keys. Authenticate with the packet's epoch key, keep only `receipt` messages, dedupe the retransmitted fragments, and hash the reassembled bytes.

## Challenge

> An expedition's satellite modem buffer was recovered. The receiver trusted only authenticated traffic and accepted fragments across key rotations.
>
> Flag format: 0xV01D{...}

Handout (`The Last Postmark.zip`): `README.md`, `keys.json` (10 epoch keys, epochs 2..11) and `packets.json` (390 packets with `epoch`, `serial`, `fragment`, `nonce`, `payload`).

![The Last Postmark challenge dialog](assets/postmark/01-challenge.png)

## Solution

The README pins down the exact wire format: the key is `keys[epoch]`, the nonce is the hex `nonce` field, the hex `payload` is ciphertext plus a 16-byte trailing tag, and the AAD is the packed header `struct.pack(">HIH", epoch, serial, fragment)`: big-endian epoch (u16), serial (u32), fragment (u16). The JSON serialization is not authenticated.

![packet anatomy: key by epoch, packed AAD, GCM open](assets/postmark/02-packet.png)

Opening all 390 packets with their epoch key: **235 authenticate, 155 fail the tag**. Checking every packet against all ten keys gives no cross-epoch hits: the AAD binds epoch, serial and fragment, so a packet only verifies under its own key.

Of the 235 authenticated packets, **80 are `receipt`** and 155 are `noise` (valid traffic, wrong message, discarded). The 80 receipts cover exactly **40 fragments, each delivered twice**: both copies carry identical 12-byte `data`, but arrive under different epochs/serials/nonces (3 fragments keep the same epoch for both copies, with a different serial). Deduping equal `(fragment, data)` pairs leaves 40 pairs, fragments 0..39 contiguous.

![390 packets -> 235 authenticated -> 80 receipts -> 40 unique fragments -> 480 bytes](assets/postmark/03-funnel.png)

![the 40 fragments and their two copies each](assets/postmark/04-fragments.png)

Concatenating the hex-decoded 12-byte chunks in fragment order gives 480 bytes. SHA-256 of those bytes starts `368de096fa3a7f65bc73a980e220fa48`.

### The script

Per-packet key selection by epoch plus a packed `>HIH` AAD across 390 packets is a short script; CyberChef could open one packet by hand, but it cannot run the selection, receipt filter and dedupe.

```python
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
```

![solve.py with each block labelled](assets/postmark/05-script.png)

![solver output](assets/postmark/06-solver.png)

## Flag

```
0xV01D{368de096fa3a7f65bc73a980e220fa48}
```
