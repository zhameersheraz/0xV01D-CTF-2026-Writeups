# The Last Observatory

**Category:** Misc · **Difficulty:** Hard · **Points:** 100 · **Author:** 0xV01D · 74 solves

A 32×24×24 binary volume is cut into three shuffled decks of run-length scan plates. Plane totals order the plates, 3D nonogram propagation rebuilds all 18,432 voxels, 288 4×4×4 rooms become a pushdown graph, and the shortest balanced walk is 7.45 trillion ticks. Reading the 30 clock ticks along that walk spells the flag.

## Challenge

> The observatory transmitted three decks of scan plates and a clock log. Recover the station and read the message along its unique shortest legal walk. Everything is offline. Indices start at zero.

![The Last Observatory challenge dialog](assets/the-last-observatory/01-challenge.png)

Handout: `The Last Observatory.zip` (10,919 bytes, SHA-256 `767f3a703ca786714b571cec04e72e989c991bffe85b08397f163baeb9ac71e4`) with `README.md`, `X.json`, `Y.json`, `Z.json` and `clock.json`. The clock starts at room 272, ends at room 117 and lists 30 ticks.

## Solution

### 1. Order the plates

The station is 32×24×24. Each deck is shuffled and each plate carries only its phase, the missing fixed coordinate modulo 13:

- `X.json`: 24 plates, fixed z, row index y, scan +x, 24 rows of length 32.
- `Y.json`: 32 plates, fixed x, row index z, scan +y, 24 rows of length 24.
- `Z.json`: 24 plates, fixed y, row index x, scan +z, 32 rows of length 24.

A row is a run-length clue: only the lengths of the one-runs are stored, not their positions. The total number of ones in a plate is still exact (the sum of all its runs), and that total is the number of ones in the plane it belongs to. Plane totals do not depend on the plate order:

- `T_X(z) = sum over all Y plates of row z totals = total of the X plate at z`
- `T_Y(x) = sum over all Z plates of row x totals = total of the Y plate at x`
- `T_Z(y) = sum over all X plates of row y totals = total of the Z plate at y`

Matching each plate's total and phase to the computed plane total leaves exactly one candidate for every coordinate. For example, X plate 7 has phase 0 and 473 ones, which matches `T_X(0) = 473`; X plate 19 has phase 1 and 541 ones, which matches `T_X(1) = 541`. The same check assigns all 24 X, 32 Y and 24 Z plates.

![three decks, plane totals, 3D nonogram, volume](assets/the-last-observatory/02-volume.png)

### 2. Rebuild the volume

With the plates ordered, every line of the volume has a run-length clue: 576 X lines of length 32, 768 Y lines of length 24 and 768 Z lines of length 24, 2,112 lines in total. The volume is a 3D nonogram.

The line solver is a small DP over `(position, runs placed)`. Forward reachability marks states reachable from the start; backward reachability marks states that can reach the end. A cell can be 0 if some valid path puts a zero there, and can be 1 if some run placement covers it; the mandatory zero between two runs counts as a zero too. Cells with only one possible value are fixed and the pass repeats.

The room layout gives a free seed: bits 60-63 of every 4×4×4 word are always ones. Those bits are the voxels with local `y mod 4 = 3` and `z mod 4 = 3`, for every x, so 1,152 cells start as 1.

Two passes fill all 18,432 cells, 12,014 of them ones. Every one of the 2,112 line clues matches the reconstructed volume.

### 3. Rooms and doors

The volume tiles into 8×6×6 = 288 rooms. Room `u` holds the 64-bit word `W`; the voxel at local `(x,y,z)` is bit `x + 4y + 16z`. The word layout is:

- bits 60-63: always `1111`
- bits 54-59: character index into `abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-`
- bits 0-53: three 18-bit doors at offsets 0, 18 and 36

Each 18-bit door is ignored when all 18 bits are ones. Otherwise bits 0-8 are the destination room (always < 288), bits 9-16 are an 8-bit tag, and bit 17 is the action: 0 pushes the tag, 1 pops it. There are 579 doors: 73 rooms have one, 139 have two and 76 have three; 295 are pushes and 284 are pops.

![room word layout, door bits, entry and exit examples](assets/the-last-observatory/03-rooms.png)

Room 272 is the entry (character `N`): word `0xf9ca317fffffffff`, doors 0 and 1 ignored, door 2 is `push tag 81 -> 279`. Room 117 is the exit (character `q`): word `0xf43aaabfffffffff`, doors 0 and 1 ignored, door 2 is `pop tag 213 -> 171`.

### 4. Shortest balanced walk

This is a pushdown system: the stack holds tags, action 0 pushes, action 1 needs the same tag on top and pops. A successful walk starts at room 272 with an empty stack and ends at room 117 with an empty stack. Every traversal costs one tick.

Let `D[p][q]` be the shortest balanced walk from p to q (same stack before and after). Then:

- `D[p][p] = 0`
- `D[p][q] = min over r of D[p][r] + D[r][q]`
- `D[p][q] = min over push p -> a (tag t), pop b -> q (tag t) of D[a][b] + 2`

This is a shortest-path problem over pairs of rooms. Dijkstra on the 288×288 pair graph finalizes only 572 pairs. The answer is:

```
D[272][117] = 7,453,928,282,108 ticks
```

The derivation DAG has 269 pairs. Its top splits as `(272 -> 247) + (247 -> 117)`, and `272 -> 247` is `push 81 (272 -> 279) + (279 -> 10) + pop 81 (10 -> 247)`: lengths `5,797,499,774,974 + 1,656,428,507,134 = 7,453,928,282,108`.

![shortest balanced walk recurrence, 7.45 trillion ticks, top of the derivation](assets/the-last-observatory/04-walk.png)

### 5. The clock

The 30 ticks are all below 7,453,928,282,108, so every reading lies on the shortest walk. Tick 0 is room 272; tick t is the room after exactly t traversals. Simulating 7.45 trillion steps is out, so the script descends the derivation DAG instead:

```python
def room_at(p, q, t):
    if p == q and dist[p][q] == 0:
        return p
    par = parent[p][q]
    if par is None:
        raise ValueError("no derivation for pair")
    if par[0] == "wrap":
        _, p0, a, b, q0 = par
        lsub = dist[a][b]
        if t == 0:
            return p
        if t <= lsub + 1:
            return room_at(a, b, t - 1)
        if t == lsub + 2:
            return q
        raise ValueError("bad tick in wrap")
    _, p0, r, q0 = par
    l1 = dist[p][r]
    if t <= l1:
        return room_at(p, r, t)
    return room_at(r, q, t - l1)
```

For a wrap node the path is `p`, then the push to `a`, the balanced subwalk `a -> b`, and the pop to `q`. For a concatenation node the left subwalk has length `dist[p][r]`; comparing `t` with that length chooses the side. Reading the 30 ticks in file order, without sorting, gives:

```
th3_sky_r3m3mb3rs_7Qw9Nz4Rp2Va
```

![the 30 clock ticks in file order, each with its room and character](assets/the-last-observatory/05-clock.png)

![rendered transcript: solve.py prints the volume stats, the shortest walk length, the 30 characters and the flag](assets/the-last-observatory/06-run.png)

The full solver is `solve.py` in the work folder: plate ordering by plane totals, the DP nonogram propagation, the room parser, the balanced-pair Dijkstra and the clock readout.

![solve.py: balanced-pair Dijkstra and room_at, annotated](assets/the-last-observatory/07-script.png)

## Flag

```
0xV01D{th3_sky_r3m3mb3rs_7Qw9Nz4Rp2Va}
```
