import hashlib
import json
from pathlib import Path

HERE = Path(__file__).parent
TRUSTED_ROOT = (HERE / "root.txt").read_text().strip()
entries = json.loads((HERE / "proofs.json").read_text())


def sha256(data):
    return hashlib.sha256(data).digest()


def leaf_hash(record):
    canonical = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return sha256(b"\x00" + canonical.encode("ascii"))


def proof_root(index, leaf, siblings):
    node = leaf
    for level, sibling in enumerate(siblings):
        sibling = bytes.fromhex(sibling)
        if (index >> level) & 1:
            node = sha256(b"\x01" + sibling + node)
        else:
            node = sha256(b"\x01" + node + sibling)
    return node.hex()


valid = []
for entry in entries:
    root = proof_root(entry["index"], leaf_hash(entry["record"]), entry["siblings"])
    if root == TRUSTED_ROOT:
        valid.append(entry)

print(f"entries: {len(entries)}  valid: {len(valid)}  rejected: {len(entries) - len(valid)}")
picked = sorted(
    (e for e in valid if e["record"]["action"] == "accept" and e["record"]["case"].startswith("M")),
    key=lambda e: e["index"],
)
print(f"picked (accept + case M): {len(picked)}")
for e in picked:
    r = e["record"]
    print(f"  index {e['index']:3d}  {r['case']}  {r['parcel']}")

answer = ":".join(e["record"]["parcel"] for e in picked)
digest = hashlib.sha256(answer.encode("utf-8")).hexdigest()
print("answer:", answer)
print(f"flag: 0xV01D{{{digest[:32]}}}")
