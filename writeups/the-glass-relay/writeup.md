# The Glass Relay

**Category:** Crypto · **Difficulty:** Hard · **Points:** 296 · **Author:** 0xCicada · 136 solves

459 dispatch records signed with Ed25519. Verify each signature over canonical JSON of `message` only, then walk the chain from `ORIGIN`: at step `i` the next dispatch needs the previous ID, step `i`, and the lane from the 51-character commissioning schedule.

## Challenge

> A mirror copied the observatory dispatch log, including unsigned rumors and valid dispatches that were never commissioned. Reassemble the commissioned route.
>
> Flag format: 0xV01D{...}

Handout (`The Glass Relay.zip`): `README.md`, `root.txt` (raw 32-byte Ed25519 public key), `schedule.txt` (51 lane letters) and `dispatch.json` (459 records, each a `message` and a hex `signature`).

![The Glass Relay challenge dialog](assets/relay/01-challenge.png)

## Solution

The README fixes the rules: the hex key in `root.txt` is trusted as-is; the signature covers canonical JSON of `message` only (sorted keys, compact separators, ASCII escapes, not the outer record); the first authorized predecessor is `ORIGIN`; and at step `i` (from 0) the next dispatch must have `previous` equal to the last chosen ID, `step == i`, and `lane == schedule[i]`.

![one dispatch record: canonical JSON of message, Ed25519 key, verdict](assets/relay/02-record.png)

Verifying all 459 records splits them into **408 signed** and **51 unsigned rumors**: exactly one bad signature per step, which is dropped. The signed records are a clean 8 per step across steps 0..50 (51 steps × 8 = 408), and at every step all 8 share the same predecessor: `ORIGIN` at step 0, then the dispatch chosen at the previous step.

So the walk is narrow: at each step take the 8 signed candidates whose `previous` equals the last chosen ID, and the schedule's lane letter selects exactly one of them.

![walking the route: 8 candidates per step, the scheduled lane picks one](assets/relay/03-walk.png)

- Step 0: 8 candidates over `ORIGIN` (lanes B, C×6, D); `schedule[0] = D` → `45537fc086cff9241c8b`.
- Step 1: 8 candidates, all with `previous = 45537fc086cff9241c8b` (lanes A×4, B, C, D×2); `schedule[1] = B` → `51a9b3ac6201a0b1b80c`.
- …and so on for all 51 steps; the scheduled lane has exactly one candidate every time.

Without the lane rule there would be 8^51 signed routes; with it there is one, and 357 of the 408 signed dispatches are never commissioned.

![the 51 chosen steps, canonical answer and flag](assets/relay/04-route.png)

### The script

459 Ed25519 verifications plus a 51-step chain walk is a short script; no online tool does that.

```python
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
```

![solve.py with each block labelled](assets/relay/05-script.png)

![solver output](assets/relay/06-solver.png)

The canonical answer is `45537fc086cff9241c8b:51a9b3ac6201a0b1b80c:59d6a858d066b409e972:9b9b53b16cee4aa28028:dda2dca7a4f8f311427f:2923d52159ab8e842b15:3ed042440e16d73a2f09:3e15916675d094a293a4:dd039d1979f02127412f:951ff9a1e952f6bf6961:4643e07f50bcd9f943f7:34b19bb59c0d4ceb5450:6bc761c3fc16167a9699:7d5b1b63a489cc2e1177:ebd23f18020b839bcbef:a9c67c0faaf64b73e66b:042ddb494bfd0bdf1ffc:35d070dcf025862b7dc1:d77da99a410231ae1e60:ee2be9c73415bfd7f4c0:2752a1bc5c5b84a26c26:aeef4e958f529b23fdbc:2e0c0310c5b4d3f5af15:f8da860139af1aafa341:44d684a505a6f919aec4:64b6e1d84aa210aef32b:f297ea14e81b945f6314:dd5a99a6dd9dbc475fd3:c289cf6a5196085ffabd:11549aecf50d72ce562a:f7a06d051414be91b8a2:7f9ff8587eee19c7a1db:7046b7c7df92b8d29d30:60a08f594c3f88b59a99:a01bccf4af5e82a7bdda:3276f7c1e0f2f7c4b643:33258eb7c0eec847f83b:ca062e78dadedd241b19:8037058d53013d9d74f5:b279e633c70c0995e1af:8e77dc755395ef0b871b:8e648d1f331bbfc7dcac:c26a047c089c89262e0e:02d330af3da0cf6559fd:f0349e0409adf9c462be:2eeac260b2c7b1df7219:7df9fcd0bdef7f2a17d1:3b35034737511623d50b:d48996c95683a96963b7:93140fe136f5aee5209f:92360c9774d8946a6136`.

## Flag

```
0xV01D{3c3f7e9d0e4997aae888e2384ef8f451}
```
