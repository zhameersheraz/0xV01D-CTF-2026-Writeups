# Night Shift — The Silent Switch

**Category:** Forensics · **Difficulty:** Hard · **Points:** 323 · **Author:** 0xV01D · 28 solves (first blood TalonSec)

Part 6 of 8 of the Night Shift chain. The surviving print command (roll 7, job 3824) renders to a receipt in the printer's strip cache: aired name `J-17`, key 68125, scene `S2638`, replay out 17. Walking the replay router log through scene `S2638` shows tx 721 committing at sample 98304 (6.000 s), which makes input 4 (`J-04`) audible on output 17.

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
> **Part 6 of 8**
>
> Recover the ticket and trace the replay output through the router log. Give the announced winner, required digits, scene ID including its letter, transaction that changed the audible input during [2,10) seconds, first affected sample from the start of the cart and newly audible input.
>
> **Answer format:** `X-00|digits|S0000|tx|sample|X-00`

![the Night Shift - The Silent Switch challenge dialog, part 6 of 8](assets/night-shift-the-silent-switch/01-challenge.png)

## The handout

Same handout as the rest of the chain: `NightShift.rar` (password `ql-qUMLJ5fx7MqrjWuObuNfBgw_iY1iQ`) holds `NightShift.zip`, 115 files and 8.6 GB extracted, including `booth/cache.prn`, `booth/router.log` and `booth/service.txt`. `START.html` is the briefing and verifier and accepts the eight-part chain 8 / 8. This part continues from Part 5, which found the last valid print command: seq 2, roll 7, job 3824.

## Solution

`cache.prn` is a strip store: each strip has `<u8 roll, u16 job, u8 strip, u8 mode, u16 length>` and a zlib payload. Every job is 24 strips of 384 bytes; mode 1 is an XOR delta against the previous strip, the first on white. Stacking the 24 strips gives a 384 x 192 bitmap (each byte is a column of 8 dots, LSB on top). Rendering roll 7, job 3824 gives the receipt for the surviving print command:

```
R7 #3824 / TX
POOL J        KEY 68125
AIRED NAME    J-17
REPLAY OUT    17
RECALL        S2638
BOOTH 2 / ON AIR
```

![the rendered receipt for roll 7 job 3824: J-17, key 68125, scene S2638, replay out 17](assets/night-shift-the-silent-switch/02-receipt.png)

The announced name is `J-17`, the required number is `68125`, and the scene is `S2638`. `router.log` is the replay matrix: `UNITY` maps every output to its own input, `SWAP` swaps two outputs' sources within the scene, a transaction executes in recorded order at `COMMIT`, and `ABORT` discards the batch. Output 17 carries input 17 at the start. Walking scene `S2638`:

- tx 719 (swap 4/12, commit at sample 3520) does not touch output 17.
- tx 720 (swap 10/17) aborts at 6500.
- tx 721: swap 17/21 at 75140, swap 21/12 at 80640, swap 17/21 again at 90070, commit at 98304. Starting from identity, after these swaps output 17 carries input 4, output 12 carries input 17, output 21 carries input 21 and output 4 carries input 12. The unrelated scene S2608 (tx 183, 83200..86120) is ignored.
- tx 722 (swap 17/4) aborts at 113271.
- tx 723 (swap 17/12) commits at 170907, after the playing.

During the caller's playing (seconds 2 to 10, samples 32768..163839) the only committed change to output 17 is tx 721 at sample 98304 (6.000 s), and the input that becomes audible is input 4, which is `J-04`.

## Flag

```
0xV01D{J-17|68125|S2638|721|98304|J-04}
```
