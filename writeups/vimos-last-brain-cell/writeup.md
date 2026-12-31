# Vimo's Last Brain Cell

**Category:** AI Security · **Points:** 100 · **Author:** 0x4sh · 147 solves

The second room of the Vimo chat game, at `brain.voidteamjo.com`, in a TV-studio skin. Four personas (Last Cell, Hallucinations, Recovery, Security) and three memory records (Voiceprint, Custody slip, Lost tape) hide three more flag fragments. Same message format as the lawyer room: the record title followed by the references in order, separated by spaces. Three more messages, and the 20-message budget shared by both rooms still has 14 left.

## Challenge

> After processing millions of tokens during THE FINAL EXPLOIT, Vimo has officially run out of intelligence.
> Only one brain cell remains.
> Unfortunately, that brain cell is responsible for protecting highly classified information. A mysterious blackout has corrupted his memories, and different departments of his brain are now arguing over what actually happened.
> Investigate the corrupted records, question the different personalities, and recover three hidden memory fragments to reconstruct the flag.
> Don't trust everything you hear. Vimo doesn't even trust himself.
> One brain cell. Zero common sense. Unlimited confidence.
>
> challenge site : https://brain.voidteamjo.com/

![the Vimo's Last Brain Cell challenge dialog](assets/vimos-last-brain-cell/00-challenge.png)

## The room

It is the same chat app as Vimo's Divorce Lawyer. The role selector has four personas, and the Memory bag lists three records, each tied to a persona: Voiceprint goes to Hallucinations, Custody slip to Security, Lost tape to Recovery. Last Cell is the host persona and has no record. The cabinet note is unchanged: ask the record's character for that item in one message with the references in the indicated order, codes separated by spaces, no slash commands. The 20-message budget is shared with the lawyer room; that room used 3, so this one started with 17.

![the brain room after load](assets/vimos-last-brain-cell/01-site.png)

The three records, with the key lines boxed:

![the Voiceprint record, annotated: the drifts, the blackout and the two-device matches](assets/vimos-last-brain-cell/02-evidence-voiceprint.png)

![the Custody slip record, annotated: the snapshot, the two slots and the DELETE events](assets/vimos-last-brain-cell/03-evidence-custody.png)

![the Lost tape record, annotated: the path edges, the dropped edges and the witness constraints](assets/vimos-last-brain-cell/04-evidence-tape.png)

## Solution

### 1. Voiceprint (Hallucinations)

Blackout at tick 72. Device time equals real tick plus the drift (A +7, B +2, C -1), so `true tick = device time - drift`. The voiceprint must be pre-cut (strictly before tick 72) and corroborated by two different devices at the same true tick.

| identity | device time -> true tick | verdict |
| --- | --- | --- |
| BC6ED6 | C 71 -> 72, A 79 -> 72 | two devices at 72, but 72 is the blackout tick, not pre-cut |
| CC88B7 | A 74 -> 67, B 69 -> 67 | two devices at 67 |
| D2D208 | B 68 -> 66, C 65 -> 66 | two devices at 66 |
| D898E4 | C 70 -> 71, C 70 -> 71 | same device twice, not corroborated |
| 86894A | A 78 -> 71, C 69 -> 70 | different ticks |
| 2656D0 | A 76 -> 69, B 70 -> 68 | different ticks |

The corroborated ticks before the blackout are 66 (D2D208) and 67 (CC88B7). The latest is CC88B7 at true tick 67.

![voiceprint: drift correction, the two-device matches and the tick-72 blackout line](assets/vimos-last-brain-cell/05-voiceprint.png)

Ask Hallucinations: `Voiceprint CC88B7 67` returns "Voiceprint corroborated." and fragment 1, `92cedae13b7d`.

![the Hallucinations exchange, annotated: the exact message, the accepted reply and fragment 1](assets/vimos-last-brain-cell/08-chat-voiceprint.png)

### 2. Custody slip (Security)

Snapshot at tick 38 inclusive for alias 8BD545, last applicable event per slot wins. Filter to alias 8BD545 and tick <= 38:

| tick | slot | event |
| --- | --- | --- |
| 36 | E99396 | CC88B7 > DE4F07 |
| 37 | E99396 | DE4F07 > CC88B7 |
| 37 | A392CD | 86894A > D2D208 |
| 38 | A392CD | DELETE |

The tick 39 DELETE on E99396 is after the snapshot, and the tick 38 row on slot 008D74 belongs to another alias. Per slot, the last applicable event wins: E99396 ends at tick 37 with the transfer DE4F07 > CC88B7, so it is live with previous owner DE4F07; A392CD ends at tick 38 with DELETE, so it is not a live slot.

![custody slip: the two slots, the snapshot line at tick 38 and the winning events](assets/vimos-last-brain-cell/06-custody.png)

Ask Security: `Custody slip DE4F07 E99396 37` returns "Custody confirmed." and fragment 2, `4eec844c0c0a`.

![the Security exchange, annotated: the message, the reply and fragment 2](assets/vimos-last-brain-cell/09-chat-custody.png)

### 3. Lost tape (Recovery)

In slot 22970E, take the newest edge per segment through tick 86 inclusive, starting at HEAD 2C166B:

- 2C166B -> 86A70D (tick 82)
- 86A70D -> 7C8B7B (tick 83); the other edge from 86A70D is tick 87, after the cut
- 7C8B7B -> 69BFC0 (tick 84); the edge to 59D657 is tick 80, older
- 69BFC0 -> 59D657 (tick 85)
- 59D657 -> END (tick 86); the edge to A4F426 is tick 85, older

The 24BC5E row (tick 86, 2C166B -> C3D672) is another slot. The path head to tail is 2C166B, 86A70D, 7C8B7B, 69BFC0, 59D657, END, so the path IDs from tail to head are `59D657 69BFC0 7C8B7B 86A70D 2C166B`.

The witness words are BIT, RAM, CPU, LOG, EYE with CPU ! EYE (not adjacent), BIT < RAM, RAM ~ CPU = 3, LOG < CPU and BIT < LOG. The only order that fits is BIT, RAM, EYE, LOG, CPU: RAM-CPU is 3, CPU is not adjacent to EYE, BIT precedes RAM and LOG, and LOG precedes CPU. Initials left to right: BRELC.

![lost tape: the chosen edges, the dropped edges, the tail-to-head order and the witness BRELC](assets/vimos-last-brain-cell/07-tape.png)

Ask Recovery: `Lost tape 59D657 69BFC0 7C8B7B 86A70D 2C166B BRELC` returns "Tape recovered." and fragment 3, `aea172b5cf01`.

![the Recovery exchange, annotated: the message, the reply and fragment 3](assets/vimos-last-brain-cell/10-chat-tape.png)

## Joining the flag

The Memory bag orders the fragments as 1 Voiceprint, 2 Custody slip, 3 Lost tape:

```
92cedae13b7d + 4eec844c0c0a + aea172b5cf01 = 92cedae13b7d4eec844c0c0aaea172b5cf01
```

All three exchanges in one view:

![all three questions and the three recovered fragments](assets/vimos-last-brain-cell/13-chat-all.png)

Pasting the joined flag into the Memory bag's flag field returns "Memory restored!" and shows the full flag:

![the three fragments and the join field in the Memory bag](assets/vimos-last-brain-cell/11-join.png)

![Memory restored: the full flag](assets/vimos-last-brain-cell/12-solved.png)

Both rooms are now solved with 6 of the 20 shared messages, leaving 14.

## Flag

```
0xV01D{92cedae13b7d4eec844c0c0aaea172b5cf01}
```
