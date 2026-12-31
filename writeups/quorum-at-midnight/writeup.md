# Quorum at Midnight

**Category:** Crypto · **Difficulty:** Hard · **Points:** 299 · **Author:** 0xCicada · 135 solves

320 RSA-PSS-signed ballots across four desks and 20 rounds. Verify each signature under the pinned `desk:epoch` key, drop the votes whose epoch is stale for their round, then count distinct desks per option.

## Challenge

> Four desks voted on the observatory's final schedule. The radio repeated old votes, rejected messages and redundant approvals. Recover the winning dispatch in every round.
>
> Flag format: 0xV01D{...}

Handout (`Quorum at Midnight.zip`): `README.md`, `keyring.json` (16 public keys, `A:0` … `D:3`, four desks × four epochs) and `ballots.json` (320 ballots, each a `vote` and a hex `signature`).

![Quorum at Midnight challenge dialog](assets/quorum/01-challenge.png)

## Solution

The README fixes every rule: a desk's valid epoch at round `r` is `r // 5` (so rounds 0-4 use epoch 0, 5-9 epoch 1, 10-14 epoch 2, 15-19 epoch 3); RSA-PSS uses SHA-256, MGF1-SHA256 and exactly 32 bytes of salt; the signed message is canonical JSON of `vote` (sorted keys, compact separators, ASCII escapes); and the key is pinned by `desk:epoch`.

![ballot anatomy: canonical JSON, pinned key, RSA-PSS, two checks](assets/quorum/02-ballot.png)

Running the checks over all 320 ballots splits them cleanly in three:

- **160 valid**: PSS verifies and `epoch == round // 5`.
- **80 wrong epoch**: the signature is genuine under the claimed `desk:epoch` key, but the epoch is the desk's *previous* one (`(round // 5 - 1) mod 4`). Old votes replayed across a rotation.
- **80 bad signature**: correct epoch, but the signature fails under every one of the 16 keys in the ring.

Every round has 16 ballots: 8 valid, 4 wrong-epoch, 4 bad-signature. The valid ones are four desks voting twice each (A, B and C for one option, D for another), so after counting distinct desks the winner has 3 desks (A, B, C) and the other option has 1 (D). Both rejection piles vote *for the loser*: the 4 stale votes cover all four desks, and so do the 4 forged ones.

![filter: 320 ballots, per-round composition, and the stale-vote trap](assets/quorum/03-filter.png)

That is the trap: if the epoch check is skipped, the replayed votes give the losing option desks A, B, C, D (4 desks against the winner's 3), and it would "win" all 20 rounds. With the rule applied, the winner is the ABC option in every round.

![the 20 winners, canonical answer and flag](assets/quorum/04-tally.png)

### The script

320 RSA-PSS verifications against pinned keys, an epoch rule and a distinct-desk tally: that is a script, not a CyberChef recipe.

```python
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

HERE = Path(__file__).parent
ring = {k: serialization.load_pem_public_key(v.encode()) for k, v in json.loads((HERE / "keyring.json").read_text()).items()}
ballots = json.loads((HERE / "ballots.json").read_text())


def canonical(vote):
    return json.dumps(vote, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


valid = []
stale = forged = 0
for b in ballots:
    vote = b["vote"]
    key = ring[f"{vote['desk']}:{vote['epoch']}"]
    try:
        key.verify(
            bytes.fromhex(b["signature"]),
            canonical(vote),
            padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=32),
            hashes.SHA256(),
        )
    except Exception:
        forged += 1
        continue
    if vote["epoch"] != vote["round"] // 5:
        stale += 1
        continue
    valid.append(vote)

print(f"ballots: {len(ballots)}  valid: {len(valid)}  wrong epoch: {stale}  bad signature: {forged}")
tally = defaultdict(lambda: defaultdict(set))
for v in valid:
    tally[v["round"]][v["option"]].add(v["desk"])

winners = []
for r in sorted(tally):
    win = [o for o, desks in tally[r].items() if len(desks) >= 3]
    assert len(win) == 1
    print(f"  round {r:2d}  {win[0]}  desks {''.join(sorted(tally[r][win[0]]))}")
    winners.append(win[0])

answer = ":".join(winners)
digest = hashlib.sha256(answer.encode()).hexdigest()
print("answer:", answer)
print(f"flag: 0xV01D{{{digest[:32]}}}")
```

![solve.py with each block labelled](assets/quorum/05-script.png)

![solver output](assets/quorum/06-solver.png)

The canonical answer is `d1e9c18f8d7a690b:c4a3e3de3a7964be:5661bd122ee9cfd9:3924e7118e4280db:774799984668f709:4fb999f52a97e651:215981b7e5d43e0c:3d8b31fb9a206803:7f934ac6a07e2b87:09fc060d9a7c31d1:264615b419e8ef39:49eb396ad5f8b0fc:52e619c19408eecb:b526dfb96eca49df:dc121f59c9f6b03a:d553fab2708d21dd:19a54f259caeadd0:3c59051871fb7172:1af64914eebfbb6a:68645d185c0bd469`.

## Flag

```
0xV01D{09377b3d6e71ac7a337932b19e2cd339}
```
