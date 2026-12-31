# Passenger 625

**Category:** Crypto · **Difficulty:** Hard · **Points:** 335 · **Author:** 3xMB · 111 solves

Five sealed stages in one handout. Each stage's answer is raw bytes fed to `vault.py`; a correct answer opens the next `FIELD.md` and its evidence. A 6×8 jigsaw, a torn MT19937 save repaired by XOR receipts, a simulated station engine, a stamped route search, and a Merkle reveal proof.

## Challenge

> Six minutes before midnight, the conductor counted 624 names.
> Nobody saw the last passenger board.
> At dawn the only witness was a photograph in forty-eight pieces.
> Keeping one corner pinned, the porter retraced his rounds.
> Each time he reached the wall, he changed hands.
>
> All tools and resources are allowed, including Linux utilities, custom scripts and AI assistants. The challenge runs locally. Every team receives the same files.
>
> Flag format `0xV01D{...}`
>
> Attachment `Passenger-625.zip`

Handout: `START_HERE.md`, `vault.py`, `requirements.txt`, `01/{FIELD.md, negatives.json, next.vlt}`. Each `next.vlt` is a one-line JSON header, LF, then an authenticated encrypted ZIP: the AEAD key is HKDF-SHA256 over the answer bytes with the header as both `info` prefix (`0xV01D/answer\x00` + header) and AAD. So there is nothing to guess: each field note describes the exact bytes to reconstruct.

## Solution

### Stage 1: The contact sheet

48 glass plates for a 6×8 photo. Each plate has a serial and four edge values `[N, E, S, W]` as found. The field note gives three rules: a zero faces the street and only the street (zero edges only on the outer border); a coupling settles to zero when both bills are added (facing edges sum to 0); the emulsion never faced the floor (no flipping, rotations only). The pin (serial 45008) holds the northwest corner.

Rotating a plate clockwise `k` quarter turns gives installed edges `installed[j] = stored[(j - k) mod 4]`. With 28 zero edges for the 28 border slots and all interior edges non-zero, a row-major backtracking search that enforces border zeros, coupling to the left/up neighbours and the pin at (0,0) finds **exactly one** photo.

![the rebuilt contact sheet: serial and turn count per cell](assets/passenger/02-contact-sheet.png)

The collector starts at the pin, walks east, drops a row and reverses direction after every row (serpentine). Each plate is written as its serial (u16 big-endian) then one byte of clockwise quarter turns: 48 × 3 = **144 bytes**. `python vault.py 01 ../01.bin` opens `02`.

```python
import json
import struct
from pathlib import Path

HERE = Path(__file__).parent
BASE = HERE / "Passenger-625"
data = json.loads((BASE / "01/negatives.json").read_text())
H, W, pin, glass = data["height"], data["width"], data["pin"], data["glass"]
pieces = [(g["serial"], g["edges"]) for g in glass]


def rotated(edges, k):
    return [edges[(j - k) % 4] for j in range(4)]


def candidates(r, c, up, left, used):
    for i, (serial, edges) in enumerate(pieces):
        if used[i] or (r == 0 and c == 0 and serial != pin):
            continue
        for k in range(4):
            n, e, s, w = rotated(edges, k)
            if (r == 0 and n != 0) or (r > 0 and (n == 0 or n != -up)):
                continue
            if (c == 0 and w != 0) or (c > 0 and (w == 0 or w != -left)):
                continue
            if (r == H - 1) != (s == 0) or (c == W - 1) != (e == 0):
                continue
            yield i, k


grid = [[None] * W for _ in range(H)]
used = [False] * len(pieces)
solutions = []


def search(pos):
    if len(solutions) > 1:
        return
    if pos == H * W:
        solutions.append([[grid[r][c] for c in range(W)] for r in range(H)])
        return
    r, c = divmod(pos, W)
    up = grid[r - 1][c][2][2] if r > 0 else None
    left = grid[r][c - 1][2][1] if c > 0 else None
    for i, k in candidates(r, c, up, left, used):
        grid[r][c] = (pieces[i][0], k, rotated(pieces[i][1], k))
        used[i] = True
        search(pos + 1)
        used[i] = False
        grid[r][c] = None


search(0)
assert len(solutions) == 1
photo = solutions[0]
roll = bytearray()
for r in range(H):
    cols = range(W) if r % 2 == 0 else range(W - 1, -1, -1)
    for c in cols:
        serial, k, _ = photo[r][c]
        roll += struct.pack(">HB", serial, k)
(HERE / "01.bin").write_bytes(roll)
for row in photo:
    print(" ".join(f"{serial:5d}/{k}" for serial, k, _ in row))
print(f"roll: {len(roll)} bytes  {roll[:12].hex()}...")
```

![stage1.py with each block labelled](assets/passenger/08-script-1.png)

### Stage 2: A torn save file

`02/checkpoint.json` holds 48 strips of 13 cells keyed by serial, in the collector order from stage 1. Turn a strip end-for-end when its installed turn count is odd, then read the first cell of every strip, the second of every strip, and so on through 13 rows; that lays out **624 MT19937 words** (48 × 13). 217 cells are `null`; the head (592) was detached before the damage.

There are 245 repair receipts `[positions, total]`, each `total` the XOR of the original 32-bit cells at those 12 positions. Bitwise XOR is linear over GF(2) per bit, so the receipts are one linear system with 245 equations in 217 unknowns (the same matrix for all 32 bits, different right-hand sides). Gaussian elimination over GF(2) gives rank 217 = unknowns, zero inconsistent rows: a unique fill.

![48 strips x 13 rows: nulls in amber, odd turns marked R](assets/passenger/03-strips.png)

Output: 624 words little-endian then the head as u16 little-endian = **2498 bytes**. `vault.py 02` opens `03`.

```python
import json
import struct
from pathlib import Path

HERE = Path(__file__).parent
BASE = HERE / "Passenger-625"
roll = (HERE / "01.bin").read_bytes()
order = [struct.unpack(">HB", roll[i:i + 3]) for i in range(0, len(roll), 3)]

cp = json.loads((BASE / "02/checkpoint.json").read_text())
strips, checks, head = cp["strips"], cp["checks"], cp["head"]
state = []
for row in range(13):
    for serial, turns in order:
        cells = strips[str(serial)]
        if turns % 2:
            cells = cells[::-1]
        state.append(cells[row])

unknown = [i for i, v in enumerate(state) if v is None]
where = {p: i for i, p in enumerate(unknown)}
rows = []
for positions, total in checks:
    mask = 0
    for p in positions:
        if state[p] is None:
            mask ^= 1 << where[p]
        else:
            total ^= state[p]
    rows.append([mask, total])

rank = 0
for col in range(len(unknown)):
    pivot = next((i for i in range(rank, len(rows)) if rows[i][0] >> col & 1), None)
    if pivot is None:
        continue
    rows[rank], rows[pivot] = rows[pivot], rows[rank]
    for i in range(len(rows)):
        if i != rank and rows[i][0] >> col & 1:
            rows[i][0] ^= rows[rank][0]
            rows[i][1] ^= rows[rank][1]
    rank += 1
assert rank == len(unknown) and all(r[0] or r[1] == 0 for r in rows)
for col in range(len(unknown)):
    row = next(r for r in rows if r[0] == 1 << col)
    state[unknown[col]] = row[1]

blob = b"".join(struct.pack("<I", w) for w in state) + struct.pack("<H", head)
(HERE / "02.bin").write_bytes(blob)
print(f"strips: {len(order)}  words: {len(state)}  nulls: {len(unknown)}  checks: {len(checks)}  rank: {rank}")
print(f"head: {head}  bytes: {len(blob)}  first words: {state[:3]}")
```

![stage2.py with each block labelled](assets/passenger/09-script-2.png)

### Stage 3: The midnight service

Restore the exhibit with `random.Random().setstate((3, tuple(words) + (head,), None))`. The simulator draws only `B(k) = getrandbits(k)`; `D(n)` repeats `B(n.bit_length())` until the value is strictly below `n` (an exact power of two keeps the extra bit). One continuous simulator walks the 89 stations in ascending order. For each station `u` a fresh ascending bag of all stations except `u` is opened, and six slots each draw: bag index `D(len(bag))` → picked station; duration `1 + D(9)`; gate mask `B(12)` until non-zero; tone `D(4)`; ticket `B(64)`.

Records are packed `>BBHBQ` = picked station, duration, gate mask, tone, ticket (no station field; that is the row). 89 × 6 = 534 records = **6942 bytes**. The first record `3f010a15021496889cc31ff6f9` matches the engine card, which confirms the state restoration and the `D(n)` rule. `vault.py 03` opens `04`.

![one slot's draws and station 0's six slots](assets/passenger/04-engine.png)

```python
import json
import random
import struct
from pathlib import Path

HERE = Path(__file__).parent
BASE = HERE / "Passenger-625"
blob = (HERE / "02.bin").read_bytes()
words = list(struct.unpack("<624I", blob[:2496]))
head = struct.unpack("<H", blob[2496:])[0]

rng = random.Random()
rng.setstate((3, tuple(words) + (head,), None))


def draw_bits(k):
    return rng.getrandbits(k)


def draw_below(n):
    bits = n.bit_length()
    while True:
        v = draw_bits(bits)
        if v < n:
            return v


engine = json.loads((BASE / "03/engine.json").read_text())
records = []
for station in range(engine["stations"]):
    bag = [s for s in range(engine["stations"]) if s != station]
    for _ in range(6):
        picked = bag.pop(draw_below(len(bag)))
        duration = 1 + draw_below(9)
        gate = draw_bits(12)
        while gate == 0:
            gate = draw_bits(12)
        tone = draw_below(4)
        ticket = draw_bits(64)
        records.append(struct.pack(">BBHBQ", picked, duration, gate, tone, ticket))

out = b"".join(records)
(HERE / "03.bin").write_bytes(out)
print(f"records: {len(records)}  bytes: {len(out)}")
print(f"first record: {out[:13].hex()}  matches engine card: {out[:13].hex() == engine['test_first_record_hex']}")
```

![stage3.py with each block labelled](assets/passenger/10-script-3.png)

### Stage 4: Seven inspectors

`04/warrant.json`: depot 0, exit 88, seven inspectors `[station, ink]`. Leave the depot at minute 0. At minute `t`, slot `s` (action byte `s`, 0..5) at the current station can be boarded iff bit `(t mod 12)` of its gate mask is set; arrival is at `t + duration`. Action 6 waits one minute. An inspector stamps you on arrival **by train only** when `(tone + arrival minute) mod 4 == ink`; stamps persist; the exit may be passed through early, but you must finish there with all seven stamps.

The future depends only on `(station, stamp mask, t mod 12)`, so Dijkstra over that state space, keyed by the objective tuple `(arrival minute, action count, action bytes)`, gives the optimum: **arrival 85, 35 actions**, lexicographically smallest byte string among all 85-minute routes. `vault.py 04` opens `05`.

![the 35 actions, the seven stamps and the action bytes](assets/passenger/05-route.png)

```python
import heapq
import json
import struct
from pathlib import Path

HERE = Path(__file__).parent
BASE = HERE / "Passenger-625"
blob = (HERE / "03.bin").read_bytes()
records = [struct.unpack(">BBHBQ", blob[i:i + 13]) for i in range(0, len(blob), 13)]
warrant = json.loads((BASE / "04/warrant.json").read_text())
depot, exit_station = warrant["depot"], warrant["exit"]
inspectors = warrant["inspectors"]
inspector_at = {}
for i, (st, ink) in enumerate(inspectors):
    inspector_at.setdefault(st, []).append((i, ink))
all_stamps = (1 << len(inspectors)) - 1

start = (depot, 0, 0)
queue = [(0, 0, b"", start)]
best = {start: (0, 0, b"")}
while queue:
    minute, count, path, node = heapq.heappop(queue)
    if best[node] != (minute, count, path):
        continue
    station, mask, residue = node
    if station == exit_station and mask == all_stamps:
        break
    moves = []
    for s in range(6):
        picked, duration, gate, tone, _ = records[station * 6 + s]
        if gate >> (minute % 12) & 1:
            arrive = minute + duration
            new_mask = mask
            for i, ink in inspector_at.get(picked, []):
                if (tone + arrive) % 4 == ink:
                    new_mask |= 1 << i
            moves.append((arrive, count + 1, path + bytes([s]), (picked, new_mask, arrive % 12)))
    moves.append((minute + 1, count + 1, path + b"\x06", (station, mask, (minute + 1) % 12)))
    for arrive, new_count, new_path, new_node in moves:
        label = (arrive, new_count, new_path)
        if new_node not in best or label < best[new_node]:
            best[new_node] = label
            heapq.heappush(queue, (arrive, new_count, new_path, new_node))

(HERE / "04.bin").write_bytes(path)
print(f"arrival: {minute}  actions: {count}  station: {station}  stamps: {bin(mask).count('1')}/{len(inspectors)}")
print(f"path: {path.hex()}")
```

![stage4.py with each block labelled](assets/passenger/11-script-4.png)

### Stage 5: The punch that was never made

Audit the winning trip: for every action write all seven possible slots in order (the six train slots plus the waiting slot `(station, 1, 4095, 4, 0)`), giving 35 × 7 = **245 leaves**. A leaf's 21 raw bytes, big-endian: action number u16, minute before acting u32, station u8, slot u8, destination u8, duration u8, mask u16, tone u8, ticket u64. `leaf = SHA256(0x00 + punch.bin + raw)`, `node = SHA256(0x01 + left + right)`, split a range of `n > 1` leaves after the largest power of two strictly below `n`, never pad.

Reveal the taken slot in every row, and also `(taken slot + 3) mod 7` when waiting or acting from an inspector station: 55 of 245 leaves. The compact proof is the hashes of the maximal subtrees that contain no revealed leaf, left to right, root omitted: **112 hashes = 3584 bytes**. `vault.py 05` opens `finish/flag.txt`.

![the 245-leaf reveal grid and the proof rules](assets/passenger/06-proof.png)

```python
import hashlib
import json
import struct
from pathlib import Path

HERE = Path(__file__).parent
BASE = HERE / "Passenger-625"
punch = (BASE / "05/punch.bin").read_bytes()
blob = (HERE / "03.bin").read_bytes()
records = [struct.unpack(">BBHBQ", blob[i:i + 13]) for i in range(0, len(blob), 13)]
warrant = json.loads((BASE / "04/warrant.json").read_text())
inspector_stations = {s for s, _ in warrant["inspectors"]}
path = (HERE / "04.bin").read_bytes()

trace = []
minute, station = 0, warrant["depot"]
for number, action in enumerate(path):
    trace.append((number, minute, station, action))
    if action == 6:
        minute += 1
    else:
        picked, duration, *_ = records[station * 6 + action]
        minute += duration
        station = picked


def split(n):
    k = 1 << (n.bit_length() - 1)
    return k // 2 if k == n else k


leaves = []
revealed = set()
for number, minute, station, action in trace:
    for s in range(7):
        if s == 6:
            dest, duration, gate, tone, ticket = station, 1, 4095, 4, 0
        else:
            dest, duration, gate, tone, ticket = records[station * 6 + s]
        raw = struct.pack(">HIBBBBHBQ", number, minute, station, s, dest, duration, gate, tone, ticket)
        if s == action or ((action == 6 or station in inspector_stations) and s == (action + 3) % 7):
            revealed.add(len(leaves))
        leaves.append(hashlib.sha256(b"\x00" + punch + raw).digest())


def tree_hash(lo, hi):
    if hi - lo == 1:
        return leaves[lo]
    k = split(hi - lo)
    return hashlib.sha256(b"\x01" + tree_hash(lo, lo + k) + tree_hash(lo + k, hi)).digest()


proof = []


def collect(lo, hi):
    if not any(p in revealed for p in range(lo, hi)):
        proof.append(tree_hash(lo, hi))
    elif hi - lo > 1:
        k = split(hi - lo)
        collect(lo, lo + k)
        collect(lo + k, hi)


collect(0, len(leaves))
(HERE / "05.bin").write_bytes(b"".join(proof))
print(f"leaves: {len(leaves)}  revealed: {len(revealed)}  proof hashes: {len(proof)}  bytes: {len(proof) * 32}")
```

![stage5.py with each block labelled](assets/passenger/12-script-5.png)

### The five seals in one run

Each stage script writes its raw answer bytes and `vault.py` opens the next seal, interleaved so every stage's evidence exists before it is read.

![rendered transcript: the five seals opening in order](assets/passenger/07-vault.png)

## Flag

```
0xV01D{the_clock_kept_my_seat_900d4d7f2ae81c0eb90c2a37}
```
