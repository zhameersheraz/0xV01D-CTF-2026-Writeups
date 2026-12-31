# Night Shift — Who Was on Air?

**Category:** Forensics · **Difficulty:** Hard · **Points:** 370 · **Author:** 0xV01D · 21 solves

Part 1 of 8 of the Night Shift chain. A GPIO ring, the GPS sync table and the tie log decide which console was on air after 21:00 UTC and when its lamp first rose for good. The edge at node 9, tick 19748 (21:00:10.000 UTC) is the starting point for the other seven parts: it picks the database revision, the rack load, the cart and the replay switch.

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
> **Part 1 of 8**
>
> After 21:00 UTC, find the first qualifying on-air lamp activation on the console controlling the broadcast. Give its node number, the raw tick at the first rising edge and UTC to the nearest millisecond.
>
> **Answer format:** `node|tick|HH:MM:SS.mmm`

![the Night Shift - Who Was on Air challenge dialog, part 1 of 8](assets/night-shift-who-was-on-air/01-challenge.png)

## The handout

`NightShift.rar` is 3,626,997,262 bytes and holds a single `NightShift.zip` (3,626,997,017 bytes). The zip unpacks to 115 files, 8,640,887,184 bytes: `START.html`, `studio/` (cue.db, cue.db-wal, gpio.ring, shift.txt, sync.csv, tie.log, uplink.pcap), `raid/` (quad.raw, ddrescue.csv, linecheck.csv, bench.log, field.txt), `booth/` (cache.prn, router.log, service.txt), `pbx/` (96 WAVs, ports.csv, latch.csv, rules.txt). The 8 GiB `quad.raw` (SHA-256 `9e6f0894a08ab85ac5c8385908b8cb7143524b6977dbcecbfabb99ef23030945`) is the only large file.

`START.html` (23,396 bytes, SHA-256 `f017c2d8bd550cdb376ce128cd814f9ff44460895a4b3208eaae41ee7471ade9`) is an Arabic, right-to-left briefing titled "الدقّة الخامسة" (The Fifth Beat). It has the handover sheet (UTC, little-endian unless stated, zero-based sample and bank indices, decimal unless hex), a section for each evidence family, and eight question cards. Its own verifier hashes the answer with `SHA-256("SB26-recut/" + n + "/" + answer.toUpperCase().replace(/\s/g, ""))` and compares it to one of eight embedded keys. Filling in the eight answers below lights the meter to 8 / 8 and shows the station's closing note: the result stands, the audio moved to another contestant during the replay by mistake, and the full beat is published as it arrived.

![START.html after the eight answers: 8 / 8, cards 01 and 02 accepted](assets/night-shift-who-was-on-air/02-start.png)

![START.html footer: the station's apology and the full beat](assets/night-shift-who-was-on-air/03-start-end.png)

## Solution

### Who was on air (`gpio.ring`, `sync.csv`, `tie.log`)

`gpio.ring` is 320 bytes: 40 records of `<u16 seq, u32 tick24, u8 node, u8 mask>`. The sequence numbers run 65520..65535 then 0..23, so the ring starts at 65520. The mask bits are program (bit 0), test (bit 1), lamp (bit 2) and interface light (bit 3).

`sync.csv` gives the GPS anchors for node 9: tick 16766958 at 20:59:40.000, tick 16776960 at 20:59:50.000, and tick 29750 at 21:00:20.000. The first pair is 10002 ticks in 10 s, so the board runs at 1000.2 Hz, and 2^24 - 16776960 = 256 ticks after 20:59:50 the counter wraps to zero. The third row agrees: 256 + 29750 = 30006 ticks is exactly 30 s. Tick 0 therefore sits at 20:59:50.2559, and `tick -> UTC` is `20:59:50.000 + (tick + 256) / 1000.2`. The row with lock `HOLD` (9821 at 21:00:00) implies 1007.7 Hz and contradicts both GPS rows, so it is ignored, as the handover sheet warns.

`tie.log` says node 4 (B) is on air until `take=A OK` at 21:00:06.400; node 9 (A) holds the broadcast until `take=B OK` at 21:00:28.102. The rejected takes (A at 03.102 `no_lock`, B at 07.200 `remote`) do nothing.

The rules for a qualifying illumination: lamp rises while program is on, on the board holding the broadcast, and both stay up for at least 0.5 s from the first edge; a lamp-only drop shorter than 50 ms during the same program is a bounce and is merged; a lamp that rose before the take does not carry over to the new board.

- Node 4, on air from 21:00:00 to 06.400: its lamp goes up at tick 101175 and down at 101475 (999.9 Hz), 300 ms. Too short, and its next lamp at 105874 is after it lost the air.
- Node 9, on air from 06.400: program went on at tick 14000 (21:00:04.253). The lamp rose at 14747 (21:00:05.000) and fell at 15900, both before the take, so that edge does not carry. After the take the lamp rises at 17201 and falls at 17294: 93 ms, a real off. It rises again at tick 19748 (21:00:10.000), drops for 24 ms at 19772..19788 (a bounce, merged), and stays on until 31752 (21:00:22.002) with program until 32101. That is the first qualifying edge.

Tick 19748 is exactly 20.000 s after 20:59:50, so the UTC time is 21:00:10.000.

![studio timeline: takes, node 4 flicker, node 9 lamp and the edge at tick 19748](assets/night-shift-who-was-on-air/04-studio.png)

## Flag

```
0xV01D{9|19748|21:00:10.000}
```

## The rest of the chain

Each part is a separate challenge with its own flag. The edge found here (node 9, tick 19748) is the input to the other seven:

| Part | Challenge | What it adds |
| --- | --- | --- |
| 2 | Night Shift — Before the Screen Changed | WAL replay: rev 842, program 21, slot 154, cart A95D27 gen 12 |
| 3 | Night Shift — Did the Rack Accept It? | pcap: last accepted load before the edge, tx 1181 |
| 4 | Night Shift — After the Controller Swap | quad.raw: zone bank orders and the four repaired seconds |
| 5 | Night Shift — The Missing Ticket | twelve seconds rebuilt, SHA-256 prefix, FSK print commands |
| 6 | Night Shift — The Silent Switch | receipt OCR and the replay router: J-17, S2638, tx 721, J-04 |
| 7 | Night Shift — Listen to the Ending | two replay heads: E83C59 at 1001, 68066E at 999 inverted |
| 8 | Night Shift — Before the Noon Bulletin | PBX ranking: E83C59 beats B55428 by 2681 us, tail 68152 |
