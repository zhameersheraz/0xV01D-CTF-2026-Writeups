# Night Shift — Before the Noon Bulletin

**Category:** Forensics · **Difficulty:** Hard · **Points:** 100 · **Author:** 0xV01D · 90 solves (first blood Thryve)

Part 8 of 8 of the Night Shift chain. Each of the 96 PBX recordings is a caller playing for 10 s and then pressing five DTMF digits; only receipts with role `AIR` whose KEY matches the digits entered count. Ranking the valid callers by the start of their fifth press gives winner `E83C59` (J-17) at 3019984 us, runner-up `B55428` (J-20) 2681 us behind, and the performer heard at the end, `68066E` (J-04), entered `68152`.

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
> **Part 8 of 8**
>
> Use only the pool printed on the ticket. Give the winner and runner-up reference IDs, the winner's time in microseconds from contest opening and the gap in microseconds. Subtract before rounding each result to the nearest integer. Finish with the digits entered by the performer heard at the end.
>
> **Answer format:** `first|second|time_us|gap_us|tail_digits`

![the Night Shift - Before the Noon Bulletin challenge dialog, part 8 of 8](assets/night-shift-before-the-noon-bulletin/01-challenge.png)

## The handout

Same handout as the rest of the chain: `NightShift.rar` (password `ql-qUMLJ5fx7MqrjWuObuNfBgw_iY1iQ`) holds `NightShift.zip`, 115 files and 8.6 GB extracted, including `pbx/` (96 WAVs, `ports.csv`, `latch.csv`, `rules.txt`) and `booth/cache.prn` (120 receipts). `START.html` is the briefing and verifier and accepts the eight-part chain 8 / 8. This part continues from Part 6 (the ticket for `J-17`: key 68125, scene `S2638`, replay out 17) and Part 7 (the second half of the playing is `68066E`, `J-04`).

## Solution

Each of the 96 WAVs is mono 16-bit, 16,384 Hz, 16 s: 10 s of playing then 6 s of tones. The tone tail is gated to exact zeros, so every run of nonzero samples is a pulse; runs shorter than 984 samples are not presses (33 WAVs carry one such blip). The first five accepted runs are the five digits, decoded by the strongest low-group (697/770/852/941 Hz) and high-group (1209/1336/1477/1633 Hz) tone. Every WAV gives five digits; across the 96 files they are 68125 (31), 68152 (22), 68725 (16), 68135 (15), 61825 (12). The finish time is the start of the fifth press.

`ports.csv` gives `counter0` (first sample of the tone tail) and `counter_end` (first sample after the file, which is `counter0 + 98304 mod 2^24`), and `latch.csv` gives the microsecond time from contest open at both counters. The rate is fixed per channel between the two points, so for a press starting `d` samples after `counter0`:

```
finish_us = latch0 + d * (latch1 - latch0) / 98304
```

`cache.prn` holds 120 receipts (rolls 4..8, jobs 3808..3831) covering 68 distinct aired names and five keys. A receipt is valid for the contest only if the role is `AIR` and the receipt's KEY equals the digits the caller actually entered: 33 receipts match (32 AIR, 1 CHECK) across 28 refs. The ranking then is:

| ref | aired | role | entered | finish us | verdict |
| --- | --- | --- | --- | --- | --- |
| BC6EE1 | J-06 | CHECK | 68125 | 2696644.061 | fastest overall, but CHECK is not accepted |
| **E83C59** | **J-17** | **AIR** | **68125** | **3019984.397** | **R7 #3824 key 68125, winner** |
| **B55428** | **J-20** | **AIR** | **68125** | **3022665.493** | **R4 #3830 key 68125, runner-up** |
| 5A932D | J-09 | AIR | 68125 | 3033604.011 | its receipts carry 61825 and 68152, no match |
| F56356 | J-21 | AIR | 68125 | 3043337.235 | R4 #3821 key 68125, third |

The winner is `E83C59` at 3019984.397 us (rounded 3019984 us); the runner-up is `B55428` at 3022665.493 us; the gap is 2681.096 us, rounded to 2681 us after subtracting. Finally, the owner of the last part of the playing is `68066E` (J-04), and its five presses spell `68152`.

![PBX ranking: accepted receipts, finish times and the winner/runner-up](assets/night-shift-before-the-noon-bulletin/02-pbx.png)

## The script

`solve.py` (`.workbuddy-ai/work/onair/solve.py`, 656 lines) runs all eight parts from the extracted `NightShift` folder: GPIO simulation, WAL replay, pcap reassembly, quad calibration and parity repair, FSK demodulation, receipt OCR and router simulation, the two-head correlation search and the PBX ranking. It ends by hashing its own eight answers against the keys in `START.html` and prints 8 / 8.

![solve.py part 8: pulses, calibration and the ranking](assets/night-shift-before-the-noon-bulletin/03-script-pbx.png)

![rendered transcript: solve.py prints the eight answers and verifies 8 / 8](assets/night-shift-before-the-noon-bulletin/04-run.png)

## Flag

```
0xV01D{E83C59|B55428|3019984|2681|68152}
```
