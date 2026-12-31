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
