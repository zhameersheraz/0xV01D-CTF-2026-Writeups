# Night Shift — Listen to the Ending

**Category:** Forensics · **Difficulty:** Expert · **Points:** 100 · **Author:** 0xV01D · 98 solves (first blood elite)

Part 7 of 8 of the Night Shift chain. The caller's playing runs from second 2 to before second 10, and the replay switch at sample 98304 cuts it into two 4-second halves. Matching each half against the 96 PBX recordings with a rate-compensated search shows the first half is `E83C59` (J-17) at rate 1001, and the second is `68066E` (J-04) at rate 999 with inverted polarity.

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
> **Part 7 of 8**
>
> Split the mono performance from second 2 up to, but excluding, second 10 at the switch. For each segment in order, identify the WAV reference without its extension, first source sample offset, playback rate in thousandths and correlation sign (+ or -).
>
> **Answer format:** `ref|offset|rate|sign|ref|offset|rate|sign`

![the Night Shift - Listen to the Ending challenge dialog, part 7 of 8](assets/night-shift-listen-to-the-ending/01-challenge.png)

## The handout

Same handout as the rest of the chain: `NightShift.rar` (password `ql-qUMLJ5fx7MqrjWuObuNfBgw_iY1iQ`) holds `NightShift.zip`, 115 files and 8.6 GB extracted, including the repaired cart audio and `pbx/` (96 WAVs, `ports.csv`, `latch.csv`, `rules.txt`). `START.html` is the briefing and verifier and accepts the eight-part chain 8 / 8. This part continues from Part 5 (the twelve seconds rebuilt from `quad.raw`) and Part 6 (the replay switch at sample 98304, where output 17 starts carrying input 4, `J-04`).

## Solution

The caller's playing is the stretch from second 2 to before second 10 of the cart. The switch at sample 98304 cuts it into two 65,536-sample halves: 2..6 s and 6..10 s. For each half, compare the forward mono audio `F` against every PBX WAV's playing region with the replay model: sample `n` of the part reads `offset + rate * n / 1000` in the reference with linear interpolation, `rate` in {999, 1000, 1001}, and Pearson correlation is taken over the full window. A rate-compensated FFT search finds the candidate, then an exact grid search over offset and rate pins it:

- 2..6 s: `E83C59` (J-17), offset 29137, rate 1001, correlation +0.931.
- 6..10 s: `68066E` (J-04), offset 67481, rate 999, correlation -0.945. The negative sign is the polarity inversion.

The two heads really do run at different speeds, and the second one is inverted. The 0..2 s and 10..12 s audio is not part of the playing and does not match either reference.

![the twelve seconds: two replay heads, the 6.000 s switch and the eight FSK bursts](assets/night-shift-listen-to-the-ending/02-cart.png)

## Flag

```
0xV01D{E83C59|29137|1001|+|68066E|67481|999|-}
```
