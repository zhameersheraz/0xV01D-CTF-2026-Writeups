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
