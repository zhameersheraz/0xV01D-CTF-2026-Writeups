# Ghost Floor

**Category:** Reverse Engineering · **Difficulty:** Hard · **Points:** 383 · **Author:** 0xCicada · 78 solves

A small browser puzzle: a 17×10 grid, three plates that open only while the ghosts hold them on a 13-tick loop, three shutters that are safe on two ticks in four, and an exit that opens on one phase. The page hashes whatever replay reaches the exit; the flag belongs only to the shortest replay, with ties broken A-Z.

## Challenge

> Your only allies are three recordings on a loop. Get through the shutters between pulses while the ghosts hold their assigned plates.
>
> Flag format: 0xV01D{...}

![the Ghost Floor challenge dialog](assets/ghost-floor/01-challenge.png)

Handout: `Ghost Floor.zip` (9,981 bytes, SHA-256 `03a1af34fd84cd1b6a1df143fd7bfa3c8c36d06483d1bae9bd6be586d0ea7095`) with six local files and no server:

| file | bytes | what it does |
| --- | --- | --- |
| `README.md` | 673 | win condition and flag recipe |
| `index.html` | 1,948 | the page: board, replay box, Replay / Rewind / Candidate flag |
| `ui.js` | 10,218 | renders the board, calls the engine, exports the receipt |
| `ui.css` | 5,202 | styling |
| `case.js` | 817 | `window.CASE`: the map, start, echoes, limit, exitPhase |
| `engine.js` | 4,745 | `Arcade`: rules for night / rally / ghost, `replay()`, SHA-256 `flag()` |

Only `type: "ghost"` is used. The README is the spec:

> Open index.html to play, or inspect engine.js and the puzzle data in case.js to construct a replay. Import your replay in the game to validate it. Choose the shortest winning uppercase sequence. For equal lengths, choose the lexicographically smallest sequence using ordinary A-Z ordering. Hash those characters only with SHA-256 and use the first 32 lowercase hex digits inside 0xV01D{...}. The Candidate Flag button does this for your finished replay.

## Solution

### The floor

`case.js` is the whole level: 17×10 rows, start `[1,1]`, 13 echoes, `limit: 80`, `exitPhase: 11`.

```
    01234567890123456
 0  #################
 1  #...A...!###...G#
 2  #.#.#.#..#...#.##
 3  #.#.#.#..#.###.##
 4  #...#..B.#....!##
 5  #####.#.###.#..##
 6  #.....#...C.#...#
 7  #.#####.#.#####.#
 8  #.......#.....!.#
 9  #################
```

- start (1,1), exit `G` at (15,1);
- plates `A` (4,1), `B` (7,4), `C` (10,6);
- shutters `!` at (8,1), (14,4), (14,8);
- everything else is floor or wall.

![the floor with the 37-move replay numbered by tick](assets/ghost-floor/02-board.png)

### The rules are ten lines of engine.js

`replay(data, "ghost", route)` runs `ghost(data, state, input)` once per character, after refusing any further input once `rule.win()` is true, and `win` is simply "standing on `G`". So a valid replay ends exactly on `G`.

![engine.js ghost(): the complete rule set, annotated](assets/ghost-floor/03-rules.png)

The points that matter:

- every control costs exactly one tick; `W` is `[0,0]` and stays on the cell, but still advances the tick and re-runs every check on the tile you are standing on;
- `ticks > 80` → dead, so there are at most 80 controls;
- `echoes[ticks % 13]` is looked up at the **new** tick, after the move;
- `A` / `B` / `C` may only be entered (or waited on) while that letter is in the held string;
- `!` is safe when `(ticks + 2x + y) % 4` is 2 or 3;
- `G` only opens when `ticks % 13 === 11`.

### The loop

`echoes` has 13 entries, so the floor repeats every 13 ticks:

```
phase :  0   1   2   3   4   5   6   7   8   9  10  11  12
held  :  -   B  AC   B   C   A  BC   -  AB   C   B  AC   -
```

Which gives each gate a set of allowed tick residues:

| gate | held at phases | allowed ticks |
| --- | --- | --- |
| A (4,1) | 2, 5, 8, 11 | t ≡ 2, 5, 8, 11 (mod 13) |
| B (7,4) | 1, 3, 6, 8, 10 | t ≡ 1, 3, 6, 8, 10 (mod 13) |
| C (10,6) | 2, 4, 6, 9, 11 | t ≡ 2, 4, 6, 9, 11 (mod 13) |
| G (15,1) | 11 only (`exitPhase`) | t ≡ 11 (mod 13) |

![the 13-phase loop and which plates are held at each phase](assets/ghost-floor/04-loop.png)

The shutters are off the loop; they run on `t mod 4`. For (14,4) and (14,8), `2x+y ≡ 0 (mod 4)`, so they are safe on ticks 2 or 3 mod 4; for (8,1), `2x+y ≡ 1`, so it is safe on ticks 1 or 2 mod 4.

### The route

Ignoring the ghosts, the shortest way from start through all three plates to `G` is 24 moves: `3 + 6 + 5 + 10` (`RRRRDDDRRDDRRRRUURRRUUUR`). It even arrives at `G` on tick 24 (phase 11, exit open) but it reaches `A` on tick 3 (phase 3 holds only `B`), so it dies at the first plate. The phase locks are what stretch the run.

The optimal replay is 37 moves:

```
DDDRLRRUUURRDDDDURRDDRRRRUULUURRURRWR
```

Split at the gates:

| leg | ticks | moves | length | what happens |
| --- | --- | --- | --- | --- |
| start → A | t1-11 | `DDDRLRRUUUR` | 11 | static 3; the route drops to row 4, crosses to col 3, climbs back to row 1, and the `R,L` at t4-5 burns 2 ticks at (2,4)/(1,4); A at **t11** (phase 11, held `AC`) |
| A → B | t12-19 | `RDDDDURR` | 8 | static 6; `D,U` at t16-17 dips to (5,5) and back to burn 2 ticks; B at **t19** (phase 6, held `BC`) |
| B → C | t20-24 | `DDRRR` | 5 | static 5, no wait; C at **t24** (phase 11, held `AC`) |
| C → G | t25-37 | `RUULUURRURRWR` | 13 | static 10 runs through (14,4) and reaches G at t34 (phase 8, closed); the answer climbs via (10,4)→(10,2)→(12,1) to (13,1) at t34, then `R` to (14,1), `W`, and `R` into G on **t37** (phase 11 = `exitPhase`) |

37 = 24 static + 13 extra (8 + 2 + 0 + 3). No shutter is ever stepped on. The 10-move C → G line through the shutter at (14,4) is not blocked as such: the route reaches (14,4) at t30, where `(30 + 32) % 4 = 2`, so the shutter is open. But it arrives at `G` at t34 and needs three waits there: `RUURRRUUUWWWR`, also 13 moves and also 37 total. It loses only on the tie-break: at tick 28 the answer plays `L` where this one plays `R`.

Every tick:

![the 37-tick trace: tick, move, cell, tile, phase, held plates](assets/ghost-floor/05-trace.png)

### Shortest, then A-Z first

Two searches agree on the answer:

1. **Forward BFS** over `(x, y, ticks)` (ticks is the depth, because every move costs one), expanding `D, L, R, U, W` in that order and keeping the frontier in path order. The first win generated is therefore both shortest and lexicographically smallest. `seen` is keyed by `(x, y, ticks)`, so the same cell at a different tick stays distinct (the `!` rule needs `t mod 4`, the exit needs `t mod 13`).
2. **Backward DP**: `dist[t][y][x]` = fewest moves from `(x,y)` at tick `t` to a win, then a greedy walk from the start always taking the first legal move that keeps `dist` decreasing. It returns the same string.

For scale, a DP count over the same state space finds **1,714,975,436** winning replays of length 37 (and 3.25×10^17 of length 50, 1.03×10^25 of length 63, 1.38×10^32 of length 76; only lengths ≡ 11 mod 13 can finish). Nothing shorter exists. With that many 37-move ties, the "ordinary A-Z ordering" clause is doing real work: it means `D < L < R < U < W`, not the on-screen button order `U, D, L, R, W`. Taking the button order as the alphabet instead yields a different valid 37-move replay, `DUDUDUDURRRRDUDDDRRDDRRRRUULUURRURRWR`, whose receipt is `0xV01D{33ede06676c8d87fb61feb309140dcbf}`, a valid-looking flag for a non-optimal tie-break. The right-corridor variant above hashes to `0xV01D{58dba94b06bf3afb812eb4ce9c808cf4}`. Only the shortest, A-Z-first replay gives the flag below.

### Validating in the game

The page was opened locally in headless Chromium, the sequence pasted into **Replay sequence**, **Replay** pressed, then **Candidate flag**:

- metrics: `Tick 37 / 80 · Plates AC · Phase 11 / 11`
- status: `Replay reached the finish. Export a candidate flag after checking its time and tie-break.`
- receipt: `0xV01D{151ab273897df1cb19f9e1382814f5c5}`

![the real page after replaying the 37-move sequence and exporting the candidate flag](assets/ghost-floor/06-replay.png)

The export button hashes whatever `state.moves` is, so any finishing replay produces *a* receipt; the receipt is the flag only when the replay is the shortest and A-Z-first one.

### The scripts

`solve.js` loads `case.js` and `engine.js` and runs the ordered BFS; `verify.js` is the backward DP plus greedy walk. Both print the same 37-character replay.

![solve.js: ordered BFS over (x, y, tick) → shortest + A-Z-first replay → SHA-256 → flag](assets/ghost-floor/07-script.png)

```
$ node solve.js
shortest length : 37
sequence        : DDDRLRRUUURRDDDDURRDDRRRRUULUURRURRWR
replay check    : OK  ticks=37  pos=(15,1)
sha256          : 151ab273897df1cb19f9e1382814f5c502e63b33da89964ab25804b87c30f5cc
flag            : 0xV01D{151ab273897df1cb19f9e1382814f5c5}
$ node verify.js
backward dp     : 37 moves
greedy replay   : DDDRLRRUUURRDDDDURRDDRRRRUULUURRURRWR
matches bfs     : true
$ printf '%s' DDDRLRRUUURRDDDDURRDDRRRRUULUURRURRWR | sha256sum
151ab273897df1cb19f9e1382814f5c502e63b33da89964ab25804b87c30f5cc *-
```

![rendered transcript: solve.js, verify.js, sha256sum](assets/ghost-floor/08-solver.png)

## Flag

```
0xV01D{151ab273897df1cb19f9e1382814f5c5}
```
