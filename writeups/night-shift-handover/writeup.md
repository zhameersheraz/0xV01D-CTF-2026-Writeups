# Night Shift Handover

**Category:** Misc · **Difficulty:** Easy · **Points:** 1 · **Author:** abomhmd · 281 solves

A plain-text handover note. Every log row carries a two-digit-per-character ack, but only the rows that are still OPEN or PENDING at the end count, and the appended updates override the rows they correct.

## First submit

I decoded the note correctly to `0xvoid{read_the_open_acks_only}`, then "fixed" the lowercase `0xvoid` to `0xV01D` to match the `Flag format: 0xV01D{...}` line in the dialog. The platform answered `Flag rejected. Case remains open.` The note's station table is `a..z` only, so the string it encodes is literally `0xvoid{read_the_open_acks_only}`, that is the flag, prefix and case included.

![first submit rejected: the flag is the lowercase 0xvoid the note decodes to](assets/night-shift-handover/05-rejected.png)

## Challenge

> The 0600 desk at Substation 7 is yours tonight. The outgoing operator left a note on the console, and the day desk is already asking for it.
>
> ## Files
>
> - `handover.txt`: the note
>
> ## Flag
>
> `0xV01D{...}`
>
> Read the note the way the person who wrote it expected you to. It is the whole challenge; there is nothing else to download.

Handout: `Night Shift Handover.txt` (3,755 bytes, SHA-256 `9bd43c9514aaa33341834645141e08f95abdd4f38e58ea354bce0b20f83ebb98`), a 73-line plain-text note.

![the Night Shift Handover challenge dialog](assets/night-shift-handover/01-challenge.png)

## Solution

The note explains its own encoding: every log row has an `ack` of 2 or 4 digits, and two digits make one character: `00..25` is `a..z`, `26..35` is `0..9`, and `36..41` are `{ } _ - . !`. The rules for which rows count are in the same block:

- only rows that are **OPEN** or **PENDING at the end of the note** are live; CLOSED and CANCELLED rows are "noise" (the `ps.` about the day desk wanting the whole log is a red herring);
- the **updates block** at the bottom "has the last word on any ack or status";
- read the live acks **from the top of the log down**.

So the updates are applied first: `#0403` ack 2506 → 2114, `#0421` ack 2115 → 0413, `#0433` ack 15 → 37, and `#0434` PENDING → CLOSED, so its row drops out. Nothing else changes status.

![the log after the 0510 updates: live rows, corrected acks, the closed row](assets/night-shift-handover/02-log.png)

That leaves 16 live rows: #0402, 0403, 0407, 0408, 0411, 0412, 0416, 0419, 0420, 0421, 0422, 0429, 0430, 0431, 0432, 0433. Their final acks, two digits at a time:

```
2623 2114 0803 3617 0400 0338 1907 0438 1415 0413 3800 0210 1838 1413 1124 37
0x   vo   id   {r   ea   d_   th   e_   op   en   _a   ck   s_   on   ly   }
```

That reads `0xvoid{read_the_open_acks_only}`, which is the flag as-is: the station table has no capitals, so the prefix the note encodes is lowercase `0xvoid`, and the `0xV01D{...}` line in the dialog is only the generic format hint.

### The script

`solve.py` builds the station table, parses the log, applies the 0510 updates, keeps the rows that are still OPEN or PENDING, decodes each ack and joins the characters.

```python
import re
import sys
from pathlib import Path

TABLE = {f"{i:02d}": chr(ord("a") + i) for i in range(26)}
TABLE.update({f"{26 + i:02d}": str(i) for i in range(10)})
TABLE.update({"36": "{", "37": "}", "38": "_", "39": "-", "40": ".", "41": "!"})


def decode(ack):
    return "".join(TABLE[ack[i:i + 2]] for i in range(0, len(ack), 2))


def load(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    rows, order = {}, []
    for line in lines:
        m = re.match(r"\[#(\d+)\]\s+(OPEN|PENDING|CLOSED|CANCELLED)\s+(.*?)\s+ack\s+(\S+)$", line)
        if m:
            rid, status, what, ack = m.groups()
            rows[rid] = {"status": status, "what": what, "ack": None if ack == "-" else ack, "fixed": False, "closed": False}
            order.append(rid)
    for line in lines:
        m = re.match(r"\[#(\d+)\]\s+(?:ack corrected to (\S+)|->\s+(OPEN|PENDING|CLOSED|CANCELLED))", line)
        if m and m.group(1) in rows:
            rid = m.group(1)
            if m.group(2):
                rows[rid]["ack"] = m.group(2)
                rows[rid]["fixed"] = True
            else:
                rows[rid]["status"] = m.group(3)
                rows[rid]["closed"] = m.group(3) == "CLOSED"
    return rows, order


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "handover.txt"
    rows, order = load(path)
    print("live rows after the 0510 updates:")
    out = []
    for rid in order:
        r = rows[rid]
        if r["status"] not in ("OPEN", "PENDING"):
            continue
        txt = decode(r["ack"])
        out.append(txt)
        note = "   (ack corrected)" if r["fixed"] else ""
        print(f"  #{rid} {r['status']:7s} ack {r['ack']:4s} -> {txt}{note}")
    dead = [rid for rid in order if rows[rid]["status"] not in ("OPEN", "PENDING")]
    upd = [rid for rid in order if rows[rid]["closed"]]
    print(f"skipped: {len(dead)} dead rows (CLOSED / CANCELLED; #{upd[0]} closed by the update)")
    msg = "".join(out)
    print("FLAG:", msg)


if __name__ == "__main__":
    main()
```

![solve.py with each block labelled](assets/night-shift-handover/03-script.png)

Rendered transcript of the run:

![rendered transcript: solve.py prints the live rows and the flag](assets/night-shift-handover/04-solver.png)

## Flag

```
0xvoid{read_the_open_acks_only}
```
