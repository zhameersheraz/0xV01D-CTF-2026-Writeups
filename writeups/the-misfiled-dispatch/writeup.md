# The Misfiled Dispatch

**Category:** Misc · **Difficulty:** Hard · **Points:** 296 · **Author:** 0xCicada · 136 solves

Seventy-two trays lost their names: 188 precedence edges and 46 "distance between paired arrivals" clues are all that is left, and they describe exactly one total order. It is a constraint puzzle: give every tray a domain of positions, and plain propagation pins all 72 of them in 7 rounds, no guessing.

## Challenge

> A pneumatic mailroom lost the names of its trays. Its monitoring log preserved precedence rules and the distance between paired arrivals.
>
> Flag format: 0xV01D{...}

![the Misfiled Dispatch challenge dialog](assets/misfiled-dispatch/01-challenge.png)

Handout: `The Misfiled Dispatch.zip` (2,518 bytes, SHA-256 `8d2a7a5abe1ce114642a5e768d04bcd86061e3a3ad897afbd4935744cafd9c8d`) with two files:

| file | bytes | SHA-256 | what it holds |
| --- | --- | --- | --- |
| `README.md` | 455 | `5c0dc773…691102f` | the rules and the flag recipe |
| `trays.json` | 16,093 | `749332c5…1093a2e` | `ids` (72), `edges` (188), `spacing` (46) |

The README states the rules:

> Arrange all 72 tray IDs exactly once. Each edge [a,b] means a precedes b. Each spacing [a,b,k] means b is exactly k positions after a. The clues have one total order. Join the IDs in that order using colons. SHA-256 and wrap the first 32 lowercase hex characters in `0xV01D{...}`.

## Solution

### The clues

- **72 tray ids**, 12 lowercase hex characters each, all distinct.
- **188 edges** `[a, b]`: `pos[a] < pos[b]`.
- **46 spacing clues** `[a, b, k]`: `pos[b] = pos[a] + k`, with `k` between 1 and 60; 19 of them are `k = 1` (b is the very next tray).

The precedence edges alone are weak: their transitive closure compares 1429 of the 2556 tray pairs, and propagating the edge bounds to a fixpoint (14 rounds) leaves 3,884 candidate `(tray, position)` pairs with **zero** positions pinned. The spacing clues are what turn the partial order into a single chain.

### Domains and propagation

Give every tray a 72-bit domain of positions, initially all 72 bits set. Three sound rules are applied until nothing changes:

- **edge** `a → b`: `dom[a]` loses every position `p ≥ max(dom[b])`, and `dom[b]` loses every position `q ≤ min(dom[a])`, arc consistency for `pos[a] < pos[b]`;
- **spacing** `[a, b, k]`: `dom[b] &= dom[a] << k` and `dom[a] &= dom[b] >> k`: only pairs exactly `k` apart survive;
- **singleton**: when a tray has a single position left, remove that position from every other tray.

![constraint propagation: candidate pairs per round and positions pinned per round](assets/misfiled-dispatch/02-propagation.png)

| round | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| candidate pairs | 5184 | 3417 | 1208 | 526 | 233 | 120 | 82 | 72 | 72 |
| positions pinned | 0 | 0 | 0 | 0 | 21 | 49 | 64 | **72** | 72 |

Round 7 leaves exactly one position per tray; round 8 changes nothing, so the fixpoint is reached. Every rule only removes values that cannot occur in any solution, and the fixpoint assigns every tray a single position, so that assignment is the **unique** total order. No branching, no backtracking, no solver library.

### The order

The 72 trays in order (position 0 top-left, position 71 bottom-right):

![the unique order: 72 trays in 8 rows of 9, amber bars mark the k=1 clues](assets/misfiled-dispatch/03-order.png)

The 46 spacing clues drawn on that order, each arc joins `a` to `b = a + k`:

![arc diagram of the 46 spacing clues over the final order](assets/misfiled-dispatch/04-arcs.png)

The long arcs are the anchors: `k = 60` ties position 11 to 71, `k = 59` ties 7 to 66, `k = 58` ties 10 to 68, `k = 57` ties 12 to 69. The 19 amber `k = 1` pairs stitch the rest together.

The sequence to hash (72 ids, 71 colons, 935 characters):

```
d2331e42b24c:ac8870344c70:22fb9f12a674:5d9ca83e4e1a:13ae746fcb34:a2220c6c601a:f7e1da34c359:be85e43333d8:e8caace2361b:312115bbc912:d7c43a09aa17:81efa671f12a:78bf796e6c5a:d1274c299a55:57feea143381:7d44e59f9e2e:55fa8d97ea9a:669e3e7796c7:5b4bb802020c:3ba944f145a3:57e0edada675:5b2d26facc35:bf9b81397b14:e6cacc2bc313:1ae2ee66be18:be0608b19f27:dd20940b1cce:f3db790424db:ba8c6ddb604b:62bed851b8b0:ba4549b80f5a:7875db99ea6c:a548601a85a4:d9a835ca3f9f:81952c2239fe:a3c7391473a2:1840a62fccac:950fc69c06e5:9c32fe761ee7:6907ae771582:f73bb3a85333:e085c68cfd6b:15116dab3952:0add7f07fc43:1d3b37b34b38:861b14ec2cd2:c138191966b7:a07b864e2c34:a675d5d38e7d:9a7d7ad219d9:cfed78dde229:54c3508b8f1a:6a8c52117498:1f57d795d597:8602451cb6b7:76d8ffba41cb:700824270524:e5a4036bf961:e396174fbc96:4d9e9aeb2ff6:20dc6c0e5675:b742d61bdd63:d9801bcccc22:5e24dbd8db43:d1191d35843e:d26429051921:255c9c269321:5e77639af939:b7da1f559f17:10da2e1b7675:c3a8f4a8a5a1:f87f6c2e915c
```

Check: all 72 ids appear exactly once, 188 / 188 edges hold, 46 / 46 spacing clues hold.

### A second, independent search

- `solve.py`: the propagation-only solver above. It asserts that every domain ends as a singleton, builds the order, re-checks all 188 edges and 46 spacing clues, joins the ids with colons and hashes.
- `verify.py`: a completely different search: place trays left to right into the first free position (predecessors must already be placed, spacing clues force the partner's position both forwards and backwards), enumerate solutions capped at two. It finds **exactly one** solution and confirms every constraint.

Both produce the same 935-character sequence and the same SHA-256.

![solve.py: 72-bit domains → edge bounds + spacing shifts + singleton elimination → order → SHA-256 → flag](assets/misfiled-dispatch/05-script.png)

```
$ python solve.py
pinned  : 72 / 72 positions
edges   : 188 / 188 hold
spacing : 46 / 46 hold
sha256  : ff6295b2fe3eef9c6715a2697769044ec60fbf79991ec8b21725e21100c99fda
flag    : 0xV01D{ff6295b2fe3eef9c6715a2697769044e}
$ python verify.py
solutions found (capped at 2): 1
all 72 ids exactly once: True | 188 edges hold: True | 46 spacings hold: True
sha256: ff6295b2fe3eef9c6715a2697769044ec60fbf79991ec8b21725e21100c99fda
flag: 0xV01D{ff6295b2fe3eef9c6715a2697769044e}
```

![rendered transcript: solve.py, verify.py](assets/misfiled-dispatch/06-solver.png)

## Flag

```
0xV01D{ff6295b2fe3eef9c6715a2697769044e}
```
