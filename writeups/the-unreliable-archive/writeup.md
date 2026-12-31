# The Unreliable Archive

**Category:** Crypto · **Difficulty:** Hard · **Points:** 299 · **Author:** 0xCicada · 134 solves

768 Merkle proofs for a 256-leaf tree, three copies per leaf. Recompute every root against the one trusted value in `root.txt`; only the copies that hit it are real.

## Challenge

> The archive mirror serves convincing copies. The printed root survived the outage. Reconcile the accession ledger using it.
>
> Flag format: 0xV01D{...}

Handout (`The Unreliable Archive.zip`): `README.md`, `root.txt` (the trusted root) and `proofs.json` (768 entries, each an `index`, a `record` and 8 `siblings`).

![The Unreliable Archive challenge dialog](assets/archive/01-challenge.png)

## Solution

The README gives the hashing rules: `leaf = SHA256(0x00 + canonical JSON(record))`, `node = SHA256(0x01 + left + right)`, and bit `k` of the leaf index says whether the carried node is the left child (`0`) or right child (`1`) at level `k`. Canonical JSON is sorted keys, compact separators, ASCII escapes: Python's `json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=True)`.

Folding one proof (leaf index 164, bits `0,0,1,0,0,1,0,1`) bottom-up ends at `d47d3a0a…`, which is exactly `root.txt`:

![one proof folded bottom-up: index 164](assets/archive/02-tree.png)

### Three copies per leaf

`proofs.json` has 768 entries for 256 leaf indices: exactly three per index, all with 8 siblings and a plausible record. Recomputing every root and comparing with `root.txt`:

- **256 verify**: one per index, 0..255, so the genuine proofs form the complete 256-leaf tree.
- **512 fail**, and they fall into two families:
  - **256 forged records** with the genuine sibling path: the `parcel` is swapped, `action`/`case` untouched.
  - **256 forged siblings**: 176 of them flip `hold`/`reject` to `accept` while keeping the record, 80 keep the record untouched.

So the mirror isn't randomly corrupt: it is stuffing the ledger with extra `accept` rows. Filtering `accept` + case starting `M` without verifying would pick 139 rows; after verification only **28** of the 80 genuine `accept` rows qualify.

![index 164: genuine, forged record, forged sibling](assets/archive/03-copies.png)

### The ledger and the flag

The 28 genuine `accept` rows with a case starting `M`, sorted by leaf index, give the canonical answer when their parcel IDs are joined with `:`. SHA-256 of that string starts `22d3cd9ca1d662ee21693c932558c1ab…`.

![the 28 verified rows, canonical answer and flag](assets/archive/04-ledger.png)

### The script

This is 768 SHA-256 Merkle folds with a custom leaf encoding, so it is a short Python script.

```python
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
```

![solve.py with each block labelled](assets/archive/05-script.png)

![solver output](assets/archive/06-solver.png)

The canonical answer is `a7c15d489c0729c5bb:3b276cdf008cf387e6:87a88a30d753612dc1:7afa2e0a6f598d1a02:74a10f7f3a0ec51891:c094455d472f546e83:105880cf39468e1331:40020f8f0deadc2e46:c06da1eae005bd5846:a2f7558b3cc1fa0d50:b5146813da5d9ff900:458363e039d94c7a5d:95283b3a4614cf4023:304dddd1ae91db8781:7386f08d1602a22041:810b77670cc7bd9c04:ebd19accdfc1ebc8be:41f456585e3d53e20e:a50a11142fb3c358fe:bd50b5c085235a1ad8:465b9b249c9b10d20a:1f64a42b272d7573a9:e2062a676abf9a4ad9:d7e1f919251763f798:48a33d8111403880ab:b2d7d4f5cee31af38e:35d3805b6041a005b4:18cd12aab6cd649474`.

## Flag

```
0xV01D{22d3cd9ca1d662ee21693c932558c1ab}
```
