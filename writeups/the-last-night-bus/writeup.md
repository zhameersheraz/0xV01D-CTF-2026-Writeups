# The Last Night Bus

**Category:** Misc · **Difficulty:** Hard · **Points:** 308 · **Author:** 0xCicada · 128 solves

A soaked city timetable: 2,573 bus trips, 54 stations, 6 stamps, a fare cap of 116 and one rule: earliest arrival at EXIT wins, then minimum fare, then the lexicographically smallest tuple of trip IDs. The six stamp trips force a skeleton of 40-minute beats; the puzzle is filling the 29-minute gaps and choosing the final connection.

## Challenge

> The city's timetable got soaked. Your route must collect six stamps, catch a final connection and stay below the fare cap.
>
> Flag format: 0xV01D{...}

![the Last Night Bus challenge dialog](assets/last-night-bus/01-challenge.png)

Handout: `The Last Night Bus.zip` (47,624 bytes, SHA-256 `e8780ab27d67a36399ad61d3223567e79b32b42b4d01630ce322971d67910996`) with two files:

| file         | bytes   | SHA-256           | what it holds                                |
| ------------ | ------- | ----------------- | -------------------------------------------- |
| `README.md`  | 593     | `76e22c9d…f07f72` | the rules, the objective and the flag recipe |
| `trips.json` | 283,670 | `5f55ebd6…e75324` | `columns` + 2,573 trips                      |

The README states the rules:

> Start at minute 0, P00. Each trip can be taken if its departure is at least your current arrival. Its fare is cumulative and its stamp, if present, is collected on arrival. Cap is 116. Reach EXIT with all six stamps ABCDEF. Choose the earliest arrival, then minimum fare, then lexicographically smallest tuple of trip IDs. Join those trip IDs with colons, hash using SHA-256 and use the first 32 lowercase hex digits in `0xV01D{...}`.

`trips.json` columns: `id, from, to, departure, arrival, fare, stamp`. 2,573 trips over 54 stations (`P00`-`P12`, `N00`-`N39`, `EXIT`), departures 0-259, arrivals 2-276, fares 3-33, and six trips that carry a stamp, one each for `A`-`F`.

## Solution

The answer is a 13-trip staircase: six stamp trips 40 minutes apart, one fare-5 connector in each gap, and a two-trip final connection that reaches EXIT at minute 249 for a total fare of 79.

![the 13-trip answer as a string-line diagram: amber stamp trips, yellow connectors, dotted waits](assets/last-night-bus/02-stringline.png)

### The six stamps force the skeleton

Each letter is carried by exactly one trip:

| stamp | trip           | window             | fare |
| ----- | -------------- | ------------------ | ---- |
| A     | `53e747a7d9fd` | P00 → P01, 1-12    | 5    |
| B     | `79642fc31965` | P02 → P03, 41-52   | 5    |
| C     | `2fc9b1dfb790` | P04 → P05, 81-92   | 5    |
| D     | `0776b2b11bbd` | P06 → P07, 121-132 | 5    |
| E     | `80798ae5ee75` | P08 → P09, 161-172 | 5    |
| F     | `0e0b377e35fd` | P10 → P11, 201-212 | 5    |

They depart at minutes 1, 41, 81, 121, 161 and 201. You start at P00 at minute 0, and `A` leaves P00 at minute 1, so `A` must be the first trip; time only moves forward, so `B`, `C`, `D`, `E`, `F` follow in that order. That leaves five 29-minute gaps (P01@12 → P02 by 41, P03@52 → P04 by 81, P05@92 → P06 by 121, P07@132 → P08 by 161, P09@172 → P10 by 201), and the final run from P11 at 212.

![the forced skeleton: six stamp trips, the five 29-minute gaps, the cheapest connectors and the final hop](assets/last-night-bus/03-skeleton.png)

### Filling the gaps

The cheapest trip in the file costs 3, so any two-trip leg costs at least 6. Every gap leg's minimum is **5**, reached by a single fare-5 direct trip:

- P01 → P02: `bc34e2f598db` 21-32 (the only direct trip)
- P03 → P04: `5da1cf5ea77e` 61-72 (the only direct trip)
- P05 → P06: `b6a97941c6f9` 101-112 (the only direct trip)
- P07 → P08: `050cf2dfc502` 141-152 (the only direct trip)
- P09 → P10: `ad4ef2b3ece5` 181-192 (fare 5; the only other direct trip is `6e13b4c979f8` 184-201 at fare 18)

Each connector leaves 9 minutes after the previous stamp arrives and lands 9 minutes before the next stamp departs: a 9-minute wait on both sides, 5 fare each.

### The final connection

From P11 at minute 212 there are four ways to finish (the other two departures from P11, `2f4759d37921` → P01 and `bb4bb55eeb6d` → N35, never reach EXIT at all):

| ending                             | arrival | last-leg fare | total fare | verdict                                     |
| ---------------------------------- | ------- | ------------- | ---------- | ------------------------------------------- |
| `b2640edec483` → `ccd03e183eda`    | **249** | 24            | 79         | chosen: earliest arrival, then minimum fare |
| `b2640edec483` → `772e8e0d6a81`    | 251     | 8             | 63         | cheaper total, but 2 minutes later          |
| `7d5e1df3a2b9` (direct P11 → EXIT) | 258     | 27            | 82         | later and dearer                            |
| `b2640edec483` → `f41ef44c0737`    | 269     | 26            | 81         | later                                       |

`b2640edec483` runs P11 → P12 221-232 (fare 5). From P12, `ccd03e183eda` reaches EXIT at 249 for 19, while the fare-3 `772e8e0d6a81` reaches it at 251. Arrival comes first, so 249 wins and the last leg costs 24.

![the fare ledger and the four endings from P11 at minute 212](assets/last-night-bus/04-tradeoff.png)

The total is `30` (six stamps × 5) + `25` (five connectors × 5) + `24` (final leg) = **79**, well under the cap of 116, so the cap never binds. Without the stamps the earliest EXIT arrival is 203, and a fare-first route would take the fare-3 trip and arrive at 251 with fare 63; both are traps.

### The answer

```
53e747a7d9fd:bc34e2f598db:79642fc31965:5da1cf5ea77e:2fc9b1dfb790:b6a97941c6f9:0776b2b11bbd:050cf2dfc502:80798ae5ee75:ad4ef2b3ece5:0e0b377e35fd:b2640edec483:ccd03e183eda
```

13 trips, arrival 249, fare 79, stamps `ABCDEF`. Every departure is at least the previous arrival, the cumulative fare never exceeds 116, and the six stamps are collected on arrival.

![the 13-trip replay, checked trip by trip](assets/last-night-bus/05-replay.png)

The route is the unique optimum: a DP count over the state space finds exactly **one** route with (arrival 249, fare 79), so the lexicographic tuple tie-break is satisfied trivially.

### Three independent runs

Three scripts reach the same 13 trips by different routes:/n/n- `solve.py`: backward DP over `(station, minute, missing stamps)`. The value is encoded as `arrival * 10000 + fare`, so `min` compares arrival first, then fare. It scans minutes backwards (waiting is free, so `best[s][t]` starts from `best[s][t+1]`), lets an EXIT trip close the route when no stamp is missing, and then walks forward taking the smallest trip id that preserves the optimal value.
- `verify.py`: uses the forced stamp chain and solves each gap as its own leg (`min fare` to reach the next stamp's station by its departure) plus the final leg (`min arrival, then fare`).
- `verify2.py`: a plain forward DP with the fare cap 116 enforced at every step.

All three return arrival 249, fare 79 and the same 13 trip ids.

![solve.py: backward DP over (station, minute, missing stamps) → greedy smallest-id walk → SHA-256 → flag](assets/last-night-bus/06-script.png)

```
$ python solve.py
arrival: 249 fare: 79 cap: 116
trips  : 13
route  : 53e747a7d9fd:bc34e2f598db:79642fc31965:5da1cf5ea77e:2fc9b1dfb790:b6a97941c6f9:0776b2b11bbd
         050cf2dfc502:80798ae5ee75:ad4ef2b3ece5:0e0b377e35fd:b2640edec483:ccd03e183eda
sha256 : 1fcd6efb707b35d1e292868d8dfed73a068b7c301b63c09a1969116c8c9d62be
flag   : 0xV01D{1fcd6efb707b35d1e292868d8dfed73a}
$ python verify.py
A  53e747a7d9fd  P00->P01  1-12  fare 5
-> B: hop fare 5  bc34e2f598db   then 79642fc31965  P02->P03  41-52  fare 5
-> C: hop fare 5  5da1cf5ea77e   then 2fc9b1dfb790  P04->P05  81-92  fare 5
-> D: hop fare 5  b6a97941c6f9   then 0776b2b11bbd  P06->P07  121-132  fare 5
-> E: hop fare 5  050cf2dfc502   then 80798ae5ee75  P08->P09  161-172  fare 5
-> F: hop fare 5  ad4ef2b3ece5   then 0e0b377e35fd  P10->P11  201-212  fare 5
final: P11@212 -> EXIT  arrival 249  fare 24  via b2640edec483:ccd03e183eda
total: 13 trips  arrival 249  fare 79 (cap 116)  stamps ABCDEF
matches solve.py: True
$ python verify2.py
forward DP (with cap 116): earliest arrival 249, min fare 79
```

![rendered transcript: solve.py, verify.py, verify2.py](assets/last-night-bus/07-solver.png)

## Flag

```
0xV01D{1fcd6efb707b35d1e292868d8dfed73a}
```

