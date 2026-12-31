# Do Not Disturb

**Category:** Misc · **Difficulty:** Medium · **Points:** 100 · **Author:** 0xCicada

One HTML file with an offline night-desk recorder and a text desk on the other end of `nc`. The handout holds every fact: four camera tapes, a freight ledger, a service book and a `const tapes` block with the event positions. The desk asks 15 questions, one per fact.

## Challenge

> At 02:15, the switchboard at the Morrow rang from an extension that had been painted over in 1978. Nobody spoke. Someone tapped six times, sneezed, and hung up.
>
> Our night porter is missing. You've got two minutes of footage, a freight ledger, and the night staff on the other end of the line. Please find 07 before the morning shift starts charging us overtime.
>
> Download the front desk files.
>
> Extract the ZIP and open NIGHT_DESK.html in a browser (it runs offline). Press Start Instance, then run the nc command shown, and keep the terminal and the hotel desk open side by side.
>
> Flag Format : 0xV01D{...}

![the Do Not Disturb challenge dialog](assets/do-not-disturb/01-challenge.png)

Handout: `Do Not Disturb.zip` (2,544,113 bytes, SHA-256 `9d865fd87f866671e62b1c21e2bc1de64463c4af8886b0b3257855eadec44dcf`) with a single file, `NIGHT_DESK.html` (3,396,630 bytes, SHA-256 `5f8addfb7cac147dc3ef9ca35167ebb7678d7149b83704baa952115992203b88`). The wall art is inline base64, the logic is about 250 lines of plain JS, and the whole tape schedule sits in one `const tapes` line:

```bash
unzip -o "Do Not Disturb.zip" -d dnd && cd dnd
firefox NIGHT_DESK.html &
grep -o 'const tapes = .*' NIGHT_DESK.html
```

```js
const tapes = {
  "feeds": [
    {"carts": [[8,"18","✦"],[26,"41","moon"],[39,"27","◆"],[51,"72","♥"]], "tests": [15,96]},
    {"carts": [[37,"48","cover"],[55,"63","cover"],[68,"94","cover"],[80,"35","cover"]], "tests": [32,113]},
    {"carts": [[23,"48","cover"],[41,"63","cover"],[54,"94","cover"],[66,"35","cover"]], "tests": [4,85]}
  ],
  "line": 4176, "open": 84,
  "pads": [[88,3],[92,1],[96,4],[100,4],[104,2],[108,5]]
}
```

![the setup on Kali: unzip the handout, open it in Firefox, pull the tape schedule with grep](assets/do-not-disturb/11-setup.png)

The `grep` output is wrapped in the figure; in the terminal it prints on one line.

## Solution

### The recorder

Four feeds, 120 seconds of tape, master clock `02:13:00 + position`:

| feed | trolleys (position -> ID) | lamp tests (position) |
| --- | --- | --- |
| 01 Reception | 8 -> 18 ✦, 26 -> 41 moon, 39 -> 27 ◆, 51 -> 72 ♥ | 15, 96 |
| 02 Linen | 37 -> 48, 55 -> 63, 68 -> 94, 80 -> 35 (all under cover) | 32, 113 |
| 03 Lift Bank | 23 -> 48, 41 -> 63, 54 -> 94, 66 -> 35 (all under cover) | 4, 85 |
| 04 Winter Garden | locked, asks for a four-digit extension on AUX 04 | none |

![the Recorder tab at 02:13:26, annotated: trolley 41 carries the moon case, cam 04 is locked behind AUX 04](assets/do-not-disturb/02-recorder.png)

Freeze at position 26 and Reception shows `SCAN 02:13:26` over the crescent-moon case, ID `41`.

### Three clocks

The service book says Reception is locked to hotel time, the other two drifted, and every blue lamp test fires at the same instant. Comparing test 1:

![lamp test 1 on all three cameras, annotated: 02:13:15, 02:13:32, 02:13:04](assets/do-not-disturb/05-lamp-tests.png)

- Reception: `02:13:15` (test 2 at `02:14:36`)
- Linen: `02:13:32` (test 2 at `02:14:53`), so 17 s fast
- Lift Bank: `02:13:04` (test 2 at `02:14:25`), so 11 s slow

`hotel = Linen stamp - 17 = Lift Bank stamp + 11`.

![three cameras, one hotel time](assets/do-not-disturb/06-timeline.png)

### Reception -> Linen -> Lift Bank

Reception scan `02:13:26` plus the 12 s belt gives hotel `02:13:38`, which Linen stamps `02:13:55` (position 55, trolley 63). All four Reception carts line up the same way, and each one reaches the Lift Bank scan 14 s after its Linen scan:

| Reception scan | +12 s (hotel) | Linen stamp | Linen trolley | Lift Bank stamp | hotel | run |
| --- | --- | --- | --- | --- | --- | --- |
| 02:13:08 (18 ✦) | 02:13:20 | 02:13:37 | 48 | 02:13:23 | 02:13:34 | J31 |
| 02:13:26 (41 moon) | 02:13:38 | 02:13:55 | 63 | 02:13:41 | 02:13:52 | K17 |
| 02:13:39 (27 ◆) | 02:13:51 | 02:14:08 | 94 | 02:13:54 | 02:14:05 | J13 |
| 02:13:51 (72 ♥) | 02:14:03 | 02:14:20 | 35 | 02:14:06 | 02:14:17 | R84 |

### The ledger

![the Dispatch ledger, annotated: latch = scan + 4 s, and K17 logs 36.4 kg against the 31.8 kg slip for plate 63](assets/do-not-disturb/03-dispatch.png)

Latch is 4 s after the scan, the brake holds 2 s, then 1 floor per 4 s, so `floors = (OPEN - LATCH - 2) / 4` from floor 02 going up. The run is the latch row, not the car that happens to open at the same time.

![the freight drive, run by run](assets/do-not-disturb/07-lift.png)

K17 is the odd one: 36.4 kg logged against the 31.8 kg slip for plate 63, so 4.6 kg extra, and `(28 - 2) / 4 = 6.5` floors puts it at 08.5, a service landing. R08 and K71 have no trolley on the Lift Bank tape and match their slips, so they are noise.

### The switchboard

![the landing between 08 and 09, and the extension 4176](assets/do-not-disturb/08-switchboard.png)

![the After-hours service book, annotated: clock rule, freight drive and switchboard strips](assets/do-not-disturb/04-servicebook.png)

The rule is join TIP from the floor below to RING from the floor above. Below 08.5 is 08 (TIP `41`), above is 09 (RING `76`), so `4176`. The handout agrees: `"line": 4176`.

### Winter Garden

Dial `4176` into AUX 04, and cam 04 comes up on hotel time. At `02:14:24` (position 84, the OPEN time of K17) badge 07 walks in, and he is a cat.

![cam 04 patched with 4176, annotated: badge 07 on a cat at 02:14:24, five brass pads below](assets/do-not-disturb/09-winter-garden.png)

Then six taps on the five brass pads, four seconds apart:

![the six pad taps, annotated: 3 1 4 4 2 5, which reads WAFFLE with the caps](assets/do-not-disturb/10-pads.png)

The caps in the last question map 1=A, 2=L, 3=W, 4=F, 5=E, so `3 1 4 4 2 5` reads W A F F L E.

### The 15 questions

| # | question | answer |
| --- | --- | --- |
| 01 | Reception trolley with the moon case | `41` |
| 02 | when it tripped the Reception scanner | `02:13:26` |
| 03 | how many seconds Linen runs ahead of Reception | `17` |
| 04 | Linen stamp on the moon case transfer | `02:13:55` |
| 05 | trolley that left Linen with it | `63` |
| 06 | how many seconds the Lift Bank camera is slow | `11` |
| 07 | Lift Bank scan of that trolley, hotel time | `02:13:52` |
| 08 | run that carried it upstairs | `K17` |
| 09 | extra kilograms on that run | `4.6` |
| 10 | seconds the motor actually ran | `26` |
| 11 | the two floors bracketing the stop | `08-09` |
| 12 | four-digit extension wired to the landing | `4176` |
| 13 | what animal is the night porter | `cat` |
| 14 | six digits tapped on the pads | `314425` |
| 15 | the name on the rota | `WAFFLE` |

`hint`, `case` and `repeat` were never used. The desk was driven by hand in the same terminal, one answer at a time; it saves progress and replays the earlier answers after a reconnect, so the session reads straight through from the banner to the flag.

![rendered transcript, part 1: banner and questions 1 to 7](assets/do-not-disturb/12-desk-1.png)

![rendered transcript, part 2: questions 8 to 15, the sign-off and the flag](assets/do-not-disturb/13-desk-2.png)

## Flag

```
0xV01D{Y0U_F0UND_M3_301594537191390811532995445537}
```
