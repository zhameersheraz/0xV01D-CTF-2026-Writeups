# Night Shift — The Missing Ticket

**Category:** Forensics · **Difficulty:** Expert · **Points:** 349 · **Author:** 0xV01D · 24 solves (first blood TalonSec)

Part 5 of 8 of the Night Shift chain. With the four zeroed rows repaired, the cart's twelve seconds give the raw interleaved PCM whose SHA-256 prefix is the first half of the answer. The second half is hidden on the return line: a 512 bit/s FSK stream carries eight printer frames, one of which is corrupt and one of which cancels an earlier print, leaving seq 2, roll 7, job 3824 as the last valid print never canceled.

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
> **Part 5 of 8**
>
> Recover all twelve seconds. Give the first 16 hex characters of SHA-256 over the raw interleaved PCM in playback order, without a WAV header. Then give the sequence number, roll and job of the last valid print command in broadcast order that was never canceled.
>
> **Answer format:** `hash16|seq|roll|job`

![the Night Shift - The Missing Ticket challenge dialog, part 5 of 8](assets/night-shift-the-missing-ticket/01-challenge.png)

## The handout

Same handout as the rest of the chain: `NightShift.rar` (password `ql-qUMLJ5fx7MqrjWuObuNfBgw_iY1iQ`) holds `NightShift.zip`, 115 files and 8.6 GB extracted, including `raid/quad.raw` (8 GiB) and `booth/cache.prn`. `START.html` is the briefing and verifier and accepts the eight-part chain 8 / 8. This part continues from Part 3 (the cart's four segments in playback order) and Part 4 (the four repaired seconds: 81272, 22174, 53042, 12807).

## Solution

Repairing the four zeroed blocks and concatenating the twelve seconds in broadcast order gives 12 x 65,536 bytes of raw stereo PCM. Its SHA-256 is `91de1cb6766d5c5c39bd6bbc8f83041daf501684bc9af6700d50ca6122428c5c`, so the first 16 hex digits are `91DE1CB6766D5C5C`.

The forward audio is `(L + R) / 2`, but the return line is carried with opposite polarity: `(L - R) / 2`. On that return signal there are eight bursts, each 4,096 samples (0.25 s = 128 bits at 512 bit/s). Each bit is 32 samples of 2048 Hz (0) or 4096 Hz (1), LSB first, no stop bits. A frame is `55 55 55 55 D3 91`, then seq u16 LE, op u8, roll u8, job u16 LE, and CRC32 IEEE LE over those six bytes. op 1 prepares, op 2 prints, op 3 cancels the print for the same roll and job. Corrupt frames are dropped.

| seq | op | roll | job | CRC | outcome |
| --- | --- | --- | --- | --- | --- |
| 65533 | 2 print | 4 | 3813 | ok | printed, never cancelled |
| 65534 | 1 prepare | 5 | 3815 | ok | |
| 65535 | 2 print | 5 | 3815 | ok | cancelled by seq 0 |
| 0 | 3 cancel | 5 | 3815 | ok | cancels roll 5 job 3815 |
| 1 | 1 prepare | 7 | 3824 | ok | |
| **2** | **2 print** | **7** | **3824** | **ok** | **last valid print, not cancelled** |
| 3 | 2 print | 8 | 3816 | E2531EDC vs E2531EDD | corrupt, ignored |
| 4 | 1 prepare | 8 | 3817 | ok | |

The message counter wraps from 65535 to 0, and time order continues through the wrap: 65533, 65534, 65535, 0, 1, 2, 3, 4. Seq 3 fails CRC, seq 0 removes the roll 5 print, so the last valid print left standing is seq 2, roll 7, job 3824.

![the twelve seconds: two replay heads, the 6.000 s switch and the eight FSK bursts](assets/night-shift-the-missing-ticket/02-cart.png)

![FSK frames in time order: the cancel at seq 0 and the corrupt seq 3](assets/night-shift-the-missing-ticket/03-fsk.png)

## The script

`solve.py` (`.workbuddy-ai/work/onair/solve.py`, 656 lines) rebuilds the twelve seconds from `quad.raw` and the ddrescue list, hashes the raw PCM, then demodulates the return line and prints the eight FSK frames. The same script also runs the other seven parts and hashes its eight answers against the keys in `START.html` (8 / 8).

![solve.py part 5a: rebuild the twelve seconds, hash, split the return line](assets/night-shift-the-missing-ticket/04-script-quad.png)

![solve.py part 5b: 512 bit/s FSK on the return line, eight frames](assets/night-shift-the-missing-ticket/05-script-fsk.png)

## Flag

```
0xV01D{91DE1CB6766D5C5C|2|7|3824}
```
