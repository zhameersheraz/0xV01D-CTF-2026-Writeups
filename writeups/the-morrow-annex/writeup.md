# The Morrow Annex

**Category:** Reverse Engineering · **Difficulty:** Hard · **Points:** 335 · **Author:** 0xCicada · 110 solves

The second handout built on the same little arcade engine as Ghost Floor: `index.html`, `ui.js`, `ui.css` and `engine.js` are byte-identical, and only `case.js` changes: this time `type: "night"`. The annex's overnight walk must stamp three checkpoints and reach the exit within 95 minutes, with a badge, service doors and camera sweeps on the board. The shortest walk is 38 moves, exactly three replays tie at that length, and the A-Z tie-break picks one of them.

## Challenge

> The annex lost its overnight sign-off. Replay the missing walk, stamp all three checkpoints and reach the exit before the tape cuts.
>
> Flag format: 0xV01D{...}

![the Morrow Annex challenge dialog](assets/morrow-annex/01-challenge.png)

Handout: `The Morrow Annex.zip` (9,954 bytes, SHA-256 `cf9069bcedc33f5370d44464e337888ae8c306474e386dc710866256074e1e6b`) with the same six local files:

| file | bytes | what it does |
| --- | --- | --- |
| `README.md` | 677 | same spec: shortest winning replay, A-Z tie-break, SHA-256, first 32 hex |
| `case.js` | 624 | `type: "night"`, the 17×11 map, `deadline: 95` |
| `engine.js` | 4,745 | `Arcade`: `night` / `rally` / `ghost` rules, `replay()`, `flag()`, identical to Ghost Floor |
| `index.html` | 1,948 | the page (identical) |
| `ui.js` | 10,218 | board renderer, replay runner, receipt export (identical) |
| `ui.css` | 5,202 | styling (identical) |

The README is the same spec as before:

> Open index.html to play, or inspect engine.js and the puzzle data in case.js to construct a replay. Import your replay in the game to validate it. Choose the shortest winning uppercase sequence. For equal lengths, choose the lexicographically smallest sequence using ordinary A-Z ordering. Hash those characters only with SHA-256 and use the first 32 lowercase hex digits inside 0xV01D{...}. The Candidate Flag button does this for your finished replay.

## Solution

### The annex

`case.js` is the whole level: 17×11 rows, `type: "night"`, `deadline: 95`. There is no `start` field: `nightStart()` hard-codes `[1,1]`.

```
    01234567890123456
 0  #################
 1  #.B...#....C...E#
 2  #.###.#.##.###.##
 3  #...#...#......##
 4  ###.#####.D.#..##
 5  #1......C...#..##
 6  #.#####.###.#.###
 7  #.....#.3...#2..#
 8  ###.#.###D#####.#
 9  #...#.....C.....#
10  #################
```

- start (1,1), exit `E` at (15,1);
- checkpoints `1` (1,5), `3` (8,7), `2` (13,7): note the layout order is 1, 3, 2, not 1, 2, 3;
- `B` badge (2,1); `D` service doors (10,4) and (9,8); `C` cameras (11,1), (8,5) and (10,9).

![the annex with the 38-move walk numbered by minute](assets/morrow-annex/02-board.png)

### The night rules

`replay(data, "night", route)` runs `night(data, state, input)` once per character and stops when `rule.win()` is true: `win` is "standing on `E`". So a valid replay ends on `E`.

![engine.js nightStart() + night(): the complete rule set, annotated](assets/morrow-annex/03-rules.png)

- state is cell, minute, badge token and a 3-bit stamp mask; every control costs one minute, `W` included;
- `minute > 95` → dead;
- `B` sets the badge; `1`, `2`, `3` OR in bits 1, 2, 4; `E` needs all three (`stamps === 7`);
- `D` needs the badge **and** `(minute + 2) % 5 ≤ 1`, i.e. minute ≡ 3 or 4 (mod 5);
- `C` is only passable on minute ≡ 3 (mod 4).

![the clock: camera minutes, door minutes, and the stamp bits](assets/morrow-annex/04-clock.png)

### The walk

The map decides almost everything. Ignoring the clock, the shortest distance from the start through the three checkpoints to `E` is:

| order | S→first | →second | →third | →E | total |
| --- | --- | --- | --- | --- | --- |
| **1 → 3 → 2** | 8 | 9 | 13 | 8 | **38** |
| 3 → 1 → 2 | 13 | 9 | 18 | 8 | 48 |
| 1 → 2 → 3 | 8 | 18 | 13 | 13 | 52 |
| 2 → 3 → 1 | 22 | 13 | 9 | 18 | 62 |
| 2 → 1 → 3 | 22 | 18 | 9 | 13 | 62 |
| 3 → 2 → 1 | 13 | 13 | 18 | 18 | 62 |

So 1 → 3 → 2 is the only order worth walking, and its 38 static moves are already a legal replay: the clock rules never bind, because the walk steps on no `C`, no `D` and no `B`, and never waits. It reaches `E` at minute 38 of 95 with stamps `111` and no badge.

The optimal replay is 38 moves:

```
DDRRDDLLRRRRRRDDRRRRUUUURRDDDDUURUUUUR
```

| leg | minutes | moves | length | what happens |
| --- | --- | --- | --- | --- |
| start → 1 | 1-8 | `DDRRDDLL` | 8 | down to (1,3) ((1,4) is a wall), right to (3,3), down to (3,5), left along row 5 to stamp `1` at (1,5); stamps `001` |
| 1 → 3 | 9-17 | `RRRRRRDDR` | 9 | row 5 to (7,5), down to (7,7), right to stamp `3` at (8,7); stamps `101` |
| 3 → 2 | 18-30 | `RRRUUUURRDDDD` | 13 | right to (11,7), up col 11 to (11,3), right to (13,3), down to stamp `2` at (13,7); stamps `111` |
| 2 → E | 31-38 | `UURUUUUR` | 8 | up to (13,5), right to (14,5), up to (14,1), right into `E` at (15,1) |

Every minute:

![the 38-minute trace: minute, move, cell, tile, badge, stamp bits](assets/morrow-annex/05-trace.png)

### Shortest, then A-Z first

Two searches agree on the answer:

1. **Forward BFS** over `(cell, minute, badge, stamps)` (minute is the depth, since every control costs one), expanding `D, L, R, U, W` in that order and keeping the frontier in path order. The first win generated is both shortest and lexicographically smallest.
2. **Backward DP** over the same state plus a greedy walk that always takes the first legal move keeping the distance decreasing; same string.

A DP count over the state space shows there are only **three** winning replays of length 38 (the next length, 39, has 114; each is one of the three shortest with a single extra step inserted). All three share the first 32 moves and differ only in how they get from (13,5) to `E`:

```
DDRRDDLLRRRRRRDDRRRRUUUURRDDDDUU + RUUUUR   <- answer: R at minute 33
                                   URUUUR
                                   UURUUR
```

`R < U`, so the first is the A-Z-first 38-move replay. The other two are valid and finish in the same time, but their receipts (`0xV01D{e927259e70ffadad359bc82570fa8db3}` and `0xV01D{991e55d38f53431e50e6511de893c8f2}`) are not the flag.

### Validating in the game

The page was opened locally in headless Chromium, the sequence pasted into **Replay sequence**, **Replay** pressed, then **Candidate flag**:

- metrics: `Minute 38 / 95 · Badge - · Stamps 111`
- status: `Replay reached the finish. Export a candidate flag after checking its time and tie-break.`
- receipt: `0xV01D{a33392f45b995a93e5966963bbdabf4b}`

![the real page after replaying the 38-move walk and exporting the candidate flag](assets/morrow-annex/06-replay.png)

### The scripts

`solve.js` loads `case.js` and `engine.js` and runs the ordered BFS; `verify.js` is the backward DP plus greedy walk; `all38.js` uses the DP table to enumerate every shortest replay.

![solve.js: ordered BFS over (cell, minute, badge, stamps) → shortest + A-Z-first walk → SHA-256 → flag](assets/morrow-annex/07-script.png)

```
$ node solve.js
shortest length : 38
sequence        : DDRRDDLLRRRRRRDDRRRRUUUURRDDDDUURUUUUR
replay check    : OK  t=38  pos=15,1  stamps=7
sha256          : a33392f45b995a93e5966963bbdabf4bdbf0dab3b0c4f4e8c5082707705b8066
flag            : 0xV01D{a33392f45b995a93e5966963bbdabf4b}
$ node verify.js
backward dp     : 38 moves
greedy replay   : DDRRDDLLRRRRRRDDRRRRUUUURRDDDDUURUUUUR
matches bfs     : true
$ node all38.js
shortest 38  count 3
DDRRDDLLRRRRRRDDRRRRUUUURRDDDDUURUUUUR  0xV01D{a33392f45b995a93e5966963bbdabf4b}
DDRRDDLLRRRRRRDDRRRRUUUURRDDDDUUURUUUR  0xV01D{e927259e70ffadad359bc82570fa8db3}
DDRRDDLLRRRRRRDDRRRRUUUURRDDDDUUUURUUR  0xV01D{991e55d38f53431e50e6511de893c8f2}
$ printf '%s' DDRRDDLLRRRRRRDDRRRRUUUURRDDDDUURUUUUR | sha256sum
a33392f45b995a93e5966963bbdabf4bdbf0dab3b0c4f4e8c5082707705b8066 *-
```

![rendered transcript: solve.js, verify.js, all38.js, sha256sum](assets/morrow-annex/08-solver.png)

## Flag

```
0xV01D{a33392f45b995a93e5966963bbdabf4b}
```
