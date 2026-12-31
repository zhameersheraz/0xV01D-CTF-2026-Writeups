# Night Shift — Did the Rack Accept It?

**Category:** Forensics · **Difficulty:** Expert · **Points:** 100 · **Author:** 0xV01D · 107 solves (first blood elite)

Part 3 of 8 of the Night Shift chain. For cart `A95D27` gen 12, the rack's approvals are scattered through a 2,623-packet UDP capture. Reassembling the `Q2` fragments and checking each load's CRC32 against its `QK` reply leaves one trap: tx 1185 was requested before the edge but acknowledged 7 ticks after it, so the last load accepted before tick 19748 is tx 1181 on port 43333.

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
> **Part 3 of 8**
>
> Find the last load the rack accepted for that cart and generation before the edge. Give the sender port, transaction ID, raw acknowledgement tick, CRC32 as eight hex digits and all four start+count pairs in playback order.
>
> **Answer format:** `port|tx|tick|crc|start+count|start+count|start+count|start+count`

![the Night Shift - Did the Rack Accept It challenge dialog, part 3 of 8](assets/night-shift-did-the-rack-accept-it/01-challenge.png)

## The handout

Same handout as the rest of the chain: `NightShift.rar` (password `ql-qUMLJ5fx7MqrjWuObuNfBgw_iY1iQ`) holds `NightShift.zip`, 115 files and 8.6 GB extracted, including `studio/uplink.pcap` and the cue database. `START.html` is the briefing and verifier and accepts the eight-part chain 8 / 8. This part continues from Part 1 (edge node 9, tick 19748) and Part 2 (cart `A95D27` gen 12).

## Solution

The capture is 189,676 bytes, 2,623 packets, all UDP to or from port 5066. Three senders appear: 43111 (196 transactions), 43112 (195) and 43333 (7). A transaction is a zlib stream split into `Q2` fragments: `"Q2"`, tx as big-endian u16, index u8, count u8, then payload. Reassembling the fragments per port and tx and inflating gives a 36-byte load message:

```
cart[3] gen u8 tick24 u32   (second u32, count u16) x4   crc32 u32
```

The CRC32 IEEE of the first 32 bytes must match the trailing u32. The rack replies `QK`, tx (big-endian), the same 4 CRC bytes, decision tick24 (little-endian u32) and a status byte; 0 accepts, anything else rejects. Incomplete, corrupt or unapproved messages do not count, and the last approval replaces the previous one.

For cart `A95D27` gen 12 the traffic is:

| port | tx | request tick | decision tick | result |
| --- | --- | --- | --- | --- |
| 43112 | 1126 | 1060 | 1075 | accepted, earlier |
| 43333 | 1180 | 18041 | 18056 | accepted |
| 43333 | 1181 | 18940 | 18955 | accepted |
| 43333 | 1182 | 19151 | 19166 | rejected, CRC stored 1F6AADB9 vs computed 1F6AADB8 |
| 43333 | 1183 | 19327 | 19342 | rejected |
| 43333 | 1184 | - | - | 4 of 5 fragments, no reply |
| 43333 | 1185 | 19718 | 19755 | accepted, 7 ticks after the edge |
| 43333 | 1186 | 19920 | 19935 | accepted, after the edge |

tx 1185 is the trap: its request tick is before the edge, but the rack's decision tick is after it. The last load accepted before tick 19748 is tx 1181 on port 43333, CRC `DBFA0784`, with the four segments in execution order.

![WAL commits and rack approvals around the edge: rev 842 and tx 1181](assets/night-shift-did-the-rack-accept-it/02-snapshot.png)

## Flag

```
0xV01D{43333|1181|18955|DBFA0784|81271+3|22171+4|53042+2|12806+3}
```
