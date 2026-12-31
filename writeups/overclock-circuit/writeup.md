# Overclock Circuit

**Category:** Reverse Engineering · **Difficulty:** Hard · **Points:** 335 · **Author:** 0xCicada · 110 solves

The third handout on the same little arcade engine: `index.html`, `ui.js`, `ui.css` and `engine.js` are byte-identical to Ghost Floor and The Morrow Annex, and only `case.js` changes: this time `type: "rally"`. A 108-marker, three-lane circuit, sixteen timing stamps, a heat cap of 6 and a 112-tick window. The shortest qualifying replay is 51 ticks; 624 replays tie at 51, and the A-Z-first one is the flag.

## Challenge

> Your pit crew found a qualifying replay format. Drive the three-lane circuit, keep the motor cool and collect all sixteen timing stamps.
>
> Flag format: 0xV01D{...}

![the Overclock Circuit challenge dialog](assets/overclock-circuit/01-challenge.png)

Handout: `Overclock Circuit.zip` (10,066 bytes, SHA-256 `3ececa6e973689b8f10e6fb022604771b6ef5421131f034632cd45b6f90c8f3e`) with the same six local files:

| file | bytes | what it does |
| --- | --- | --- |
| `README.md` | 682 | same spec: shortest winning replay, A-Z tie-break, SHA-256, first 32 hex |
| `case.js` | 1,940 | `type: "rally"`, the 108-row track, 16 `cells`, `limit: 112`, `maxHeat: 6` |
| `engine.js` | 4,745 | `Arcade`: `night` / `rally` / `ghost` rules, `replay()`, `flag()`, identical to the previous two |
| `index.html` | 1,948 | the page (identical) |
| `ui.js` | 10,218 | board renderer, replay runner, receipt export (identical) |
| `ui.css` | 5,202 | styling (identical) |

The README is the same spec again:

> Open index.html to play, or inspect engine.js and the puzzle data in case.js to construct a replay. Import your replay in the game to validate it. Choose the shortest winning uppercase sequence. For equal lengths, choose the lexicographically smallest sequence using ordinary A-Z ordering. Hash those characters only with SHA-256 and use the first 32 lowercase hex digits inside 0xV01D{...}. The Candidate Flag button does this for your finished replay.

## Solution

### The circuit

`case.js` is a 108-row track (markers 0-107), three lanes each, plus the 16 stamp markers `[4, 10, 16, 22, 31, 37, 43, 49, 58, 64, 70, 76, 85, 91, 97, 103]`, `limit: 112` and `maxHeat: 6`. Each row is three characters, one per lane:

```
marker  track   note
  0     ...     start, lane 1
  1     X..
  2     ..X
  3     ...
  4     X.P     stamp 1: P in lane 2
  5     ..S     wet: lane 2
  6     X..
  7     ...
  8     ..X
  9     .X.
 10     P..     stamp 2: P in lane 0
 11     S.X     wet: lane 0
 12     ...
```

`X` is a wall (collision), `S` is wet (crossable only at speed ≤ 2) and `P` is the stamp lane. The track is four blocks of 27 markers; in each block the four stamps sit at offsets 4, 10, 16 and 22. There are 56 `X` tiles and 12 `S` tiles.

![the circuit: 4 blocks of 27 markers, 16 stamps, and the cells the 51-tick answer drives on](assets/overclock-circuit/02-track.png)

### The rules

`replay(data, "rally", route)` runs `rally(data, state, input)` once per character; `rule.win` is `pos === track.length - 1` (marker 107). The state starts as `{ pos:0, speed:0, lane:1, heat:0, cells:0, ticks:0 }`.

![engine.js rally(): the complete rule set, annotated](assets/overclock-circuit/03-rules.png)

- every input is one tick, `ticks > 112` closes the window;
- `A` accelerate: `speed = min(4, speed + 1)`, `heat += 2`;
- `B` brake: `speed = max(0, speed - 2)`, `heat = max(0, heat - 2)`;
- `L` / `R` steer: `lane ± 1` (must stay 0..2), `heat = max(0, heat - 1)`;
- `C` coast: `heat = max(0, heat - 2)`, speed unchanged;
- `heat > 6` → motor overheated;
- then the car moves `speed` markers forward **in the new lane**, reading every marker from `pos + 1` to `pos + speed`:
  - `X` → collision;
  - `S` with `speed > 2` → wet surface;
  - `P` at a stamp marker → collect that stamp;
  - a stamp marker crossed without `P` → missed timing stamp;
- `pos = min(pos + speed, 107)`, and reaching 107 requires `cells === 0xFFFF` (all sixteen).

There is no "do nothing" control: speed persists, so `C` is the only way to cool without slowing, and `B` is the only way to slow down (by 2). Speed 2 is the natural cruise: fast enough to make progress, slow enough for every `S` tile.

### The state is small

Every stamp marker must be crossed on its `P` tile, so in any reachable state the stamp mask is a prefix of the 16 stamps, fixed by the position: `cells` = bits for all stamp markers ≤ `pos`. The state is therefore just `(pos, speed, lane, heat)`: 108 × 5 × 3 × 7 = 11,340 states per tick, and 112 ticks.

Two searches agree on the answer:

1. **Forward BFS** over `(pos, speed, lane, heat, cells)` (ticks is the depth), expanding `A, B, C, L, R` in A-Z order and keeping the frontier in path order. The first win generated is both shortest and lexicographically smallest.
2. **Backward DP** over `(t, pos, speed, lane, heat)` (with `cells` derived from `pos`) plus a greedy walk that takes the first legal move keeping the distance decreasing; same string.

A DP count finds **624** winning replays of length 51 (and 13,096 of length 52). The engine's `keys` string is `"ALRBC"`; using that order as the alphabet also returns the same 51-tick replay, so unlike Ghost Floor the tie-break is not a trap here: the A-Z-first replay is also the `ALRBC`-first one.

### The drive

The optimal replay is 51 moves:

```
AARLLCRCRLAABLRCRCLLRLAABRLCRCLRLCRRABLLRACRCLLRALA
```

Split at the sixteen stamps:

![the lap sheet: 16 stamps and the finish, with the moves, speed and heat of every leg](assets/overclock-circuit/04-stamps.png)

| leg | ticks | moves | what happens |
| --- | --- | --- | --- |
| start → 1 | 1-3 | `AAR` | `A,A` → speed 2, heat 4; `R` to lane 2 takes stamp 1 at marker 4 and the wet tile at 5 |
| 1 → 2 | 4-6 | `LLC` | down to lane 0 for stamp 2 at 10 and the wet 11 |
| 2 → 3 | 7-9 | `RCR` | lane 1, coast, lane 2 for stamp 3 at 16 and the wet 17 |
| 3 → 4 | 10-11 | `LA` | lane 1, `A` to speed 3 takes stamp 4 at 22 |
| 4 → 5 | 12-15 | `ABLR` | `A` to speed 4, `B` back to 2, weave to lane 1 for stamp 5 at 31 and the wet 32 |
| 5 → 6 | 16-18 | `CRC` | lane 2 for stamp 6 at 37 and the wet 38 |
| 6 → 7 | 19-21 | `LLR` | to lane 1 for stamp 7 at 43 and the wet 44 |
| 7 → 8 | 22-23 | `LA` | lane 0, `A` to speed 3 takes stamp 8 at 49 |
| 8 → 9 | 24-27 | `ABRL` | `A` to speed 4, `B` to 2, lane 0 for stamp 9 at 58 and the wet 59 |
| 9 → 10 | 28-30 | `CRC` | lane 1 for stamp 10 at 64 and the wet 65 |
| 10 → 11 | 31-33 | `LRL` | lane 0 for stamp 11 at 70 and the wet 71 |
| 11 → 12 | 34-36 | `CRR` | lane 2 for stamp 12 at 76 |
| 12 → 13 | 37-42 | `ABLLRA` | `A` to 3, `B` to 1, `L,L,R` across the lanes, `A` to 2 for stamp 13 at 85 and the wet 86, the longest leg |
| 13 → 14 | 43-45 | `CRC` | lane 2 for stamp 14 at 91 and the wet 92 |
| 14 → 15 | 46-48 | `LLR` | lane 1 for stamp 15 at 97 and the wet 98 |
| 15 → 16 | 49-50 | `AL` | `A` to speed 3, `L` to lane 0 takes stamp 16 at 103 |
| 16 → finish | 51 | `A` | `A` to speed 4, into the finish at marker 107 with `cells = 0xFFFF` |

Every tick:

![the 51-tick trace: tick, move, position, speed, lane, heat, stamps, P/S tiles crossed](assets/overclock-circuit/05-trace.png)

What the lap does:

- it cruises at speed 2 with heat 0-3, and makes three short speed-4 bursts: `A,A` at t11-12 and t23-24, and `A,L,A` at t49-51;
- the first two bursts are braked back to 2 (`B` at t13 and t25) before the wet tile that follows the next stamp;
- all 12 `S` tiles are crossed at speed 2, each on the same tick as the stamp immediately before it (markers 5, 11, 17, 32, 38, 44, 59, 65, 71, 86, 92, 98);
- heat peaks at 4, below `maxHeat` 6: `A` adds 2, every `L`/`R` removes 1 and every `C`/`B` removes 2, so the weaving pays for the accelerations;
- no `X` is ever touched, and the finish is reached on tick 51 of 112.

### Validating in the game

The page was opened locally in headless Chromium, the sequence pasted into **Replay sequence**, **Replay** pressed, then **Candidate flag**:

- metrics: `Tick 51 / 112 · Speed 4 · Heat 3 / 6 · Stamps 16 / 16`
- status: `Replay reached the finish. Export a candidate flag after checking its time and tie-break.`
- receipt: `0xV01D{703e78f1310408728cd98eb6d4a38ad9}`

![the real page after replaying the 51-move sequence and exporting the candidate flag](assets/overclock-circuit/06-replay.png)

### The scripts

`solve.js` loads `case.js` and `engine.js` and runs the ordered BFS; `verify.js` is the backward DP plus greedy walk; `count.js` counts the winning replays per length.

![solve.js: ordered BFS over (pos, speed, lane, heat, cells) → shortest + A-Z-first replay → SHA-256 → flag](assets/overclock-circuit/07-script.png)

```
$ node solve.js
shortest length : 51
sequence        : AARLLCRCRLAABLRCRCLLRLAABRLCRCLRLCRRABLLRACRCLLRALA
replay check    : OK  ticks=51  pos=107  cells=65535
sha256          : 703e78f1310408728cd98eb6d4a38ad9c3229e8e68e751d47795be3351b8ddc0
flag            : 0xV01D{703e78f1310408728cd98eb6d4a38ad9}
$ node verify.js
backward dp     : 51 moves
greedy replay   : AARLLCRCRLAABLRCRCLLRLAABRLCRCLRLCRRABLLRACRCLLRALA
matches bfs     : true
$ node count.js
shortest 51  count 624
next     52  count 13096
$ printf '%s' AARLLCRCRLAABLRCRCLLRLAABRLCRCLRLCRRABLLRACRCLLRALA | sha256sum
703e78f1310408728cd98eb6d4a38ad9c3229e8e68e751d47795be3351b8ddc0 *-
```

![rendered transcript: solve.js, verify.js, count.js, sha256sum](assets/overclock-circuit/08-solver.png)

## Flag

```
0xV01D{703e78f1310408728cd98eb6d4a38ad9}
```
