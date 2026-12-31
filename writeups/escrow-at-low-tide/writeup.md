# Escrow at Low Tide

**Category:** Crypto · **Difficulty:** Hard · **Points:** 302 · **Author:** 0xCicada · 133 solves

Nine custodian shares, five still current. Rebuild the AES-256 key from them, open 128 GCM envelopes, keep the one record that is a crate manifest, hash its sorted crate IDs.

## Challenge

> A flood split the harbor controller's maintenance kit across seven safes. Recover the officially authorized crate manifest before the next tide.
>
> Flag format: 0xV01D{...}

Handout (`Escrow at Low Tide.zip`): `README.md`, `custodians.json` (9 shares, each one `x` plus 32 values and a status) and `envelopes.json` (128 envelopes with hex nonce and hex payload).

![the Escrow at Low Tide challenge dialog](assets/escrow/01-challenge.png)

## Solution

The README is a full recipe: use the five `status: current` shares, Lagrange-interpolate each of the 32 positions at `x = 0` over GF(257) to get the AES-256 key, then open the envelopes in log order (AES-256-GCM, AAD = envelope ID) and keep the authenticated `crate-manifest`.

### The key

`custodians.json` has nine rows: five marked `current` (x = 102, 231, 133, 47, 5) and four `retired`. Every row is one x and 32 values, i.e. one column per key byte. Five points determine a unique degree-4 polynomial, so each column has exactly one fit; the retired rows are noise.

![the nine shares, five current highlighted](assets/escrow/02-shares.png)

For position 0 the five points are (102, 112), (231, 52), (133, 158), (47, 177), (5, 230). Lagrange at zero over GF(257) gives 145 = `0x91`. Repeating for positions 0..31 gives the key:

```
91746085dec4685902a7e852f31f4d842b8d553ecd459e2ff98fe90c7653df5d
```

![Lagrange interpolation for key byte 0](assets/escrow/03-interpolate.png)

### The envelopes

Each payload is ciphertext plus a 16-byte tag; the nonce is 12 bytes; AAD is the UTF-8 envelope ID. Decrypting all 128 in order, 43 fail the tag check and 85 authenticate. Of those, 84 are `inventory` records with a single crate each, and exactly one, `harbor-0073`, is the `crate-manifest`. The rejects are not random: every third envelope (index 0, 3, 6, ...) has a forged tag.

![128 envelopes: 43 rejected, 84 inventory, harbor-0073 the manifest](assets/escrow/04-envelopes.png)

### The manifest and the flag

`harbor-0073` decrypts to 12 crate IDs. Sort them lexicographically, join with `:`, take SHA-256 and keep the first 32 hex digits.

![the manifest record, canonical answer, SHA-256 and flag](assets/escrow/05-manifest.png)

### The script

No online tool covers the first step (a 32-column Lagrange fit over GF(257) from a custom JSON layout), so the whole chain is scripted. (With the key in hand, CyberChef's AES-GCM block could open a single envelope, but 128 of them with per-ID AAD is faster in the same loop.)

```python
import hashlib
import json
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

HERE = Path(__file__).parent
P = 257

custodians = json.loads((HERE / "custodians.json").read_text())
envelopes = json.loads((HERE / "envelopes.json").read_text())


def lagrange_at_zero(points):
    total = 0
    for i, (xi, yi) in enumerate(points):
        num = den = 1
        for j, (xj, _) in enumerate(points):
            if i != j:
                num = num * (-xj) % P
                den = den * (xi - xj) % P
        total = (total + yi * num * pow(den, P - 2, P)) % P
    return total


current = [c for c in custodians if c["status"] == "current"]
key = bytes(
    lagrange_at_zero([(c["x"], c["values"][pos]) for c in current])
    for pos in range(32)
)
print("key:", key.hex())

aes = AESGCM(key)
manifest = None
ok = reject = 0
for env in envelopes:
    blob = bytes.fromhex(env["payload"])
    try:
        plain = aes.decrypt(
            bytes.fromhex(env["nonce"]),
            blob[:-16] + blob[-16:],
            env["id"].encode("utf-8"),
        )
    except Exception:
        reject += 1
        print(f"{env['id']}  reject")
        continue
    ok += 1
    rec = json.loads(plain)
    if rec["kind"] == "crate-manifest":
        manifest = rec
        print(f"{env['id']}  ok  crate-manifest  {len(rec['crates'])} crates")
    else:
        print(f"{env['id']}  ok  inventory  {rec['crates'][0]}")

canonical = ":".join(sorted(manifest["crates"]))
digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
print(f"authenticated: {ok}  rejected: {reject}")
print("canonical:", canonical)
print(f"flag: 0xV01D{{{digest[:32]}}}")
```

![solve.py with each block labelled](assets/escrow/06-script.png)

![solver output](assets/escrow/07-solver.png)

The canonical answer is `059d8ceec1c98f:5514e5d18dc7d3:58606bdded1936:5ea9e739c2d0c5:82f6ebaab25f51:8c9251b269335a:9726a7a5854981:9856068dde62bc:9a79254590d36a:9cf6b064b49b4d:c2426c1562f824:f1f737b4794c80`.

## Flag

```
0xV01D{fa1191130c44cb1d01b27298b2b0555d}
```
