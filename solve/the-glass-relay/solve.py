import hashlib
import json
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

HERE = Path(__file__).parent
public_key = Ed25519PublicKey.from_public_bytes(bytes.fromhex((HERE / "root.txt").read_text().strip()))
schedule = (HERE / "schedule.txt").read_text().strip()
records = json.loads((HERE / "dispatch.json").read_text())


def canonical(message):
    return json.dumps(message, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


by_step = {}
for record in records:
    message = record["message"]
    try:
        public_key.verify(bytes.fromhex(record["signature"]), canonical(message))
    except InvalidSignature:
        continue
    by_step.setdefault(message["step"], []).append(message)

previous = "ORIGIN"
chosen = []
for step, lane in enumerate(schedule):
    matches = [m for m in by_step.get(step, []) if m["previous"] == previous and m["lane"] == lane]
    assert len(matches) == 1
    chosen.append(matches[0]["id"])
    previous = matches[0]["id"]

print(f"records: {len(records)}  signed: {sum(len(v) for v in by_step.values())}  steps: {len(schedule)}")
for step, (lane, cid) in enumerate(zip(schedule, chosen)):
    print(f"  step {step:2d}  lane {lane}  {cid}")

answer = ":".join(chosen)
digest = hashlib.sha256(answer.encode()).hexdigest()
print("answer:", answer)
print(f"flag: 0xV01D{{{digest[:32]}}}")
