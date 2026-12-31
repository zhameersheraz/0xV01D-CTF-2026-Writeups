# Night Shift — Before the Screen Changed

**Category:** Forensics · **Difficulty:** Hard · **Points:** 100 · **Author:** 0xV01D · 107 solves (first blood avengershaihum)

Part 2 of 8 of the Night Shift chain. At the first qualifying lamp edge (node 9, tick 19748, 21:00:10.000 UTC) the question is which committed revision of the cue database was installed. The database ends at rev 847, so it has to be replayed from its WAL commit by commit; the last commit at or before the edge is rev 842: program 21, slot 154, cart `A95D27` gen 12.

## Challenge

> **SIDE B — Night Shift** | DFIR
>
> At 7:12 a.m., the studio phone lights up. The winner of last night's radio contest has left a message: "I played it twice in the car. I know that's me at the start. You even left in the little mistake. But halfway through, someone else takes over. Who's playing the rest?"
>
> Another contestant has challenged the result. The program director needs an explanation before the noon bulletin. You have the station recorder, the studio logs and the phone system recordings from October 9, 2026. Reconstruct what went on air and decide who earned the prize.
>
> Download: `NightShift.rar` · RAR Password: `ql-qUMLJ5fx7MqrjWuObuNfBgw_iY1iQ`
>
> Extract `NightShift.zip` from the RAR, then extract its contents and open `NightShift/START.html` in a modern browser. Allow **13 GiB** of free space. Work on copies of the SQLite database and its WAL together.
>
> **Submission:** wrap your answer exactly as `0xV01D{<answer>}`. Use ASCII digits; separate fields with `|`; keep leading zeros in port labels and timestamps. **Hex values must be UPPERCASE.** Use decimal unless a field calls for hex. All sample and bank indices start at zero.
>
> **Part 2 of 8**
>
> At that first edge, which committed database revision was in effect? Follow the program channel to its assigned slot. Give the revision, channel, slot, cart ID and generation.
>
> **Answer format:** `revision|channel|slot|cart|gen`

![the Night Shift - Before the Screen Changed challenge dialog, part 2 of 8](assets/night-shift-before-the-screen-changed/01-challenge.png)

## The handout

Same handout as the rest of the chain: `NightShift.rar` (password `ql-qUMLJ5fx7MqrjWuObuNfBgw_iY1iQ`) holds `NightShift.zip`, 115 files and 8.6 GB extracted, including `studio/cue.db` with `studio/cue.db-wal`, the GPIO ring and logs, the rack image and the PBX recordings. `START.html` is the briefing and verifier and accepts the eight-part chain 8 / 8. The chain is solved in order, so this part starts from the edge found in Part 1: node 9, tick 19748, 21:00:10.000 UTC.

## Solution

`cue.db` is 8,192 bytes and `cue.db-wal` is 66,056 bytes. The WAL header has page size 1024 and 63 frames of 24 + 1024 bytes, which form 17 commits. Applying the frames page by page and reading `state`, `patch` and `deck` at each commit gives the revision history:

| rev | state.tick24 | program | patch[program].slot | deck[slot] cart, gen |
| --- | --- | --- | --- | --- |
| 841 | 19571 | 54 | 52 | 5CC534, 1 |
| **842** | **19734** | **21** | **154** | **A95D27, 12** |
| 843 | 19760 | 51 | 108 | 14CDA1, 4 |

Rev 842 takes effect at tick 19734 (21:00:09.986) and rev 843 at 19760 (21:00:10.012). The edge is at tick 19748, so the last installed revision at the edge is 842: `state.program = 21`, `patch[21].slot = 154`, `deck[154] = A95D27 gen 12`. The final state after all commits is rev 847 (`program 11 -> slot 184 -> 34498D gen 5`), which is why the WAL has to be replayed instead of read at the end.

![WAL commits and rack approvals around the edge: rev 842 and tx 1181](assets/night-shift-before-the-screen-changed/02-snapshot.png)

## Flag

```
0xV01D{842|21|154|A95D27|12}
```
