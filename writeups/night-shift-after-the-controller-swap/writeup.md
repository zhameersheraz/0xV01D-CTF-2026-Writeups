# Night Shift — After the Controller Swap

**Category:** Forensics · **Difficulty:** Expert · **Points:** 100 · **Author:** 0xV01D · 104 solves (first blood elite)

Part 4 of 8 of the Night Shift chain. The 8 GiB four-bank image is a RAID-like stripe set with a moving parity block and swapped bank order per zone. `linecheck.csv` and the saved pointers in `bench.log` pin both zone maps, and `ddrescue.csv` marks 118 zeroed rows, four of which fall in the cart's twelve seconds: 81272, 22174, 53042 and 12807.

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
> **Part 4 of 8**
>
> For each zone, list the first stripe's parity bank followed by its three data banks in read order. Give the parity step relative to that list (+1 or -1). Finish with every logical second of the cart that required data recovery, in playback order.
>
> **Answer format:** `A0,A1,A2,A3|step|B0,B1,B2,B3|step|s1,s2,...`

![the Night Shift - After the Controller Swap challenge dialog, part 4 of 8](assets/night-shift-after-the-controller-swap/01-challenge.png)

## The handout

Same handout as the rest of the chain: `NightShift.rar` (password `ql-qUMLJ5fx7MqrjWuObuNfBgw_iY1iQ`) holds `NightShift.zip`, 115 files and 8.6 GB extracted, including `raid/quad.raw` (8 GiB), `raid/ddrescue.csv`, `raid/linecheck.csv` and `raid/bench.log`. `START.html` is the briefing and verifier and accepts the eight-part chain 8 / 8. This part continues from Part 3, which fixed the cart's four segments in playback order: 81271+3, 22171+4, 53042+2, 12806+3.

## Solution

`quad.raw` is 8,589,934,592 bytes, four banks of 2 GiB in reader order H27 (0), G10 (1), C81 (2), F92 (3). A row in a bank is 65,536 bytes, one data second; each bank has 32,768 rows, so there are 32,768 logical stripes and 98,304 seconds. A stripe `s` is four 64 KiB blocks spread across the four banks: seconds `3s`, `3s+1`, `3s+2` and the XOR parity of the three. The blocks sit in a cyclic bank order, starting right after the parity block, and the parity moves one step per row. Zones are decided by logical row: A is rows 0..16383, B is rows 16384..32767.

The saved pointers in `bench.log` are H27 201, G10 153, C81 193 and F92 230; G10's factory value 215 is not used. A logical row `s` sits at physical row `(ptr + s - 184) mod 32768` in each bank. `linecheck.csv` gives CRC32 values of whole 64 KiB rows for a few logical rows and pins the cyclic order without guessing:

- Row 327: G10 row 296 = second 981, F92 row 373 = 982, H27 row 344 = 983, so C81 row 336 is parity. Order at row 327: `[C81, G10, F92, H27]`.
- Row 328: F92 row 374 = 984, H27 row 345 = 985, C81 row 337 = 986, so G10 row 297 is parity. Order at row 328: `[G10, F92, H27, C81]`.

That makes zone A's list at its first row (row 0) `1,3,0,2` with parity step `+1`. For zone B, row 20428 gives G10 = 61284, H27 = 61285, F92 = 61286 with C81 as parity, and row 20429 gives C81 = 61287, G10 = 61288, H27 = 61289 with F92 as parity, so the list at row 16384 is `2,1,0,3` with step `-1`. XOR parity checks on random rows in both zones agree with both maps.

`ddrescue.csv` lists 118 rows of 64 KiB as bad; on disk they are all zero. Mapping each bad row back through the pointer formula and the zone order gives 26 parity rows and 92 data seconds. The cart's twelve seconds (81271..81273, 22171..22174, 53042..53043, 12806..12808) hit four of them, in broadcast order: 81272, 22174, 53042 and 12807. Each is rebuilt by XORing the four blocks of its stripe.

![quad.raw layout: banks, pointers, zone orders and the four repaired seconds](assets/night-shift-after-the-controller-swap/02-quad.png)

## Flag

```
0xV01D{1,3,0,2|+1|2,1,0,3|-1|81272,22174,53042,12807}
```
