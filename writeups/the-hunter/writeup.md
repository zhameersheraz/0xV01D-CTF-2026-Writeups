# The Hunter

**Category:** Cloud & OSINT · **Points:** 214 · **Author:** na1f · 143 solves

A profile picture, a reel and its audio. The tapping on the reel is tap code, the three words it spells are a what3words address, and the avatar caption is the first half of a Bloodborne line.

## First submit

Seven wrong guesses before the right one. I sent `0xV01D{fear_the_duke.chest.asks}` (the avatar caption `f34r_th3` de-leeted), `0xV01D{greyfriars_kirkyard_duke.chest.asks}` and `0xV01D{greyfriars_kirk_duke.chest.asks}` (the place the what3words square resolves to), `0xV01D{old_blood_duke.chest.asks}` and `0xV01D{fear_the_old_blood_duke.chest.asks}` (the Bloodborne quote de-leeted), `0xV01D{m_hunt_duke.chest.asks}` (the account handle) and `0xV01D{f34r_th3_duke.chest.asks}` (the caption verbatim, but only half the quote). All seven came back `Flag rejected. Case remains open.` `part1_part2` is the whole quote as the account writes it in leet: `f34r_th3` on the avatar (part1) and `0ld_bl00d` in the account's bio (part2), so `f34r_th3_0ld_bl00d`, and `word1.word2.word3` are the tapped words. Submitted as-is, `0xV01D{f34r_th3_0ld_bl00d_duke.chest.asks}` went through.

![first submit rejected: the caption de-leeted is not part1_part2](assets/the-hunter/07-rejected.png)

![second submit rejected: the kirkyard around the square is not part1_part2](assets/the-hunter/08-rejected.png)

![third submit rejected: the kirk the square sits in is not part1_part2 either](assets/the-hunter/09-rejected.png)

![fourth submit rejected: old_blood alone is not part1_part2](assets/the-hunter/10-rejected.png)

![fifth submit rejected: the full quote de-leeted is not part1_part2 either](assets/the-hunter/11-rejected.png)

![sixth submit rejected: the account handle is not part1_part2 either](assets/the-hunter/12-rejected.png)

![seventh submit rejected: the caption verbatim is only half the quote](assets/the-hunter/13-rejected.png)

## Challenge

> On a foggy night, a man was seen standing among the tombstones in an old graveyard. Something about him felt wrong, so I recorded him before he vanished into the mist.
> He kept tapping on the gravestone, like he was sending a signal.
> When I rewatched the footage, I heard a strange sound hidden in the background, a sound I could not identify.
> I tracked down his account "m.hunt". Follow it, and you may learn where he will show up again.
>
> Flag format: 0xV01D{part1_part2_word1.word2.word3}
>
> Use lowercase letters only.

Handout: `The Hunter.zip` (3,644,650 bytes, SHA-256 `288371271c82f1e2e5dedce77968d77bdd54f22ca1dda7db1246f2c279a9a1d4`) with `profile-picture.webp` (1600×1600, 854,512 bytes), `tapcode-reel.mp4` (1080×1920, 40 s, 30 fps, 2,725,073 bytes) and `tapcode.wav` (44.1 kHz mono, 38.5 s, 3,395,718 bytes).

![the The Hunter challenge dialog](assets/the-hunter/01-challenge.png)

## Solution

**The picture.** A Bloodborne-style hunter, and in the top-left corner the only text in the image: `f34r_th3`, "fear the", the first half of the game's most quoted line, "Fear the old blood." The file itself is a Meta AI generation: the XMP packet says publisher `Meta` and `trainedAlgorithmicMedia`, and the C2PA manifest names `Meta AI` (signed 2026-10-02, action 2026-12-07). No EXIF.

![profile-picture.webp: f34r_th3 in the corner, Meta AI provenance in the metadata](assets/the-hunter/02-picture.png)

**The reel and the wav.** The reel is a 40-second static frame of the same hunter with the caption `...Beasts all over the shop...`, Father Gascoigne's line, same game again, and the confirmation that the avatar caption is a Bloodborne quote. Its audio track is exactly `tapcode.wav` (up to AAC coding noise): 80 taps, in 26 runs. The taps are identical knocks; only the timing carries data: 0.31 s between taps of one number, 0.66 s between the two numbers of a letter, 0.86 s between letters, 1.86 s between words.

![the 26 runs of taps, grouped into letters and words](assets/the-hunter/03-taps.png)

Two runs make one letter: the first count is the row, the second the column in the standard 5×5 tap-code square (`a b c d e / f g h i k / l m n o p / q r s t u / v w x y z`). Reading the pairs top down:

```
(1,4) (4,5) (2,5) (1,5)   (1,3) (2,3) (1,5) (4,3) (4,4)   (1,1) (4,3) (2,5) (4,3)
  d     u     k     e       c     h     e     s     t       a     s     k     s
```

`duke chest asks`, three words, which with dots is `duke.chest.asks`: a what3words address.

**Where he will show up again.** `what3words.com/duke.chest.asks` resolves to one 3 m square at `55.946650, -3.192269`, nearest place Edinburgh. On the map the square sits inside the **Greyfriars Kirk** building, in the middle of Greyfriars Kirkyard (labels around it: Greyfriars Kirk, Greyfriars Kirkyard, Greyfriars Bobby's Grave, City Of The Dead Tours). The what3words API gives the same coordinates (`mapapi.what3words.com/api/convert-to-coordinates`), and a reverse geocode returns `Greyfriars Kirk, Greyfriars Place, Edinburgh EH1 2QQ`.

![what3words ///duke.chest.asks: a 3 m square inside Greyfriars Kirk, Edinburgh](assets/the-hunter/04-what3words.png)

**The flag.** `0xV01D{part1_part2_word1.word2.word3}`: `part1_part2` is the Bloodborne quote the account spells in leet, both halves: `f34r_th3` on the avatar (part1) and `0ld_bl00d` in the bio (part2), so `f34r_th3_0ld_bl00d`, and `word1.word2.word3` are the three tapped words, `duke.chest.asks`. The dialog's "use lowercase letters only" means lowercase (no capitals), leet digits included. So the flag is `0xV01D{f34r_th3_0ld_bl00d_duke.chest.asks}`.

### The script

`solve.py` reads `tapcode.wav`, finds the tap onsets from a 5 ms RMS envelope, groups them into runs, decodes each pair of runs as (row, col), asks what3words for the coordinates and Nominatim for the place name, then puts the leet quote `f34r_th3_0ld_bl00d` in front of the three words.

```python
import json
import sys
import urllib.parse
import urllib.request
import wave
from pathlib import Path

import numpy as np

SQUARE = "abcdefghiklmnopqrstuvwxyz"
src = Path(sys.argv[1] if len(sys.argv) > 1 else "tapcode.wav")

w = wave.open(str(src))
sr = w.getframerate()
a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0

win = int(0.005 * sr)
n = len(a) // win
env = np.sqrt((a[:n * win].reshape(n, win) ** 2).mean(axis=1))
on = env > 0.02
onsets = [i * win / sr for i in range(n) if on[i] and (i == 0 or not on[i - 1])]

runs = []
for t in onsets:
    if runs and t - runs[-1][-1] < 0.5:
        runs[-1].append(t)
    else:
        runs.append([t])

letters = []
for k in range(0, len(runs), 2):
    row, col = len(runs[k]), len(runs[k + 1])
    letters.append(SQUARE[(row - 1) * 5 + (col - 1)])
    if k + 2 < len(runs) and runs[k + 2][0] - runs[k + 1][-1] > 1.2:
        letters.append(" ")
words = "".join(letters)
print(f"taps: {len(onsets)}  runs: {len(runs)}  text: {words}")

w3w = words.replace(" ", ".")
api = "https://mapapi.what3words.com/api/convert-to-coordinates?words=" + urllib.parse.quote(w3w) + "&format=json"
data = json.load(urllib.request.urlopen(api, timeout=20))
lat, lng = data["coordinates"]["lat"], data["coordinates"]["lng"]
print(f"what3words: ///{w3w} -> {lat:.6f}, {lng:.6f}  nearest place: {data['nearestPlace']}, {data['country']}")

rev = ("https://nominatim.openstreetmap.org/reverse?lat=%.6f&lon=%.6f&format=jsonv2&zoom=18" % (lat, lng))
req = urllib.request.Request(rev, headers={"User-Agent": "the-hunter-solve/1.0"})
place = json.load(urllib.request.urlopen(req, timeout=20))
print("reverse geocode:", place["display_name"])

quote = "f34r_th3_0ld_bl00d"
flag = "0xV01D{" + quote + "_" + w3w + "}"
print("profile picture + bio quote:", quote)
print("FLAG:", flag)
```

![solve.py with each block labelled](assets/the-hunter/05-script.png)

Rendered transcript of the run:

![rendered transcript: tap code, what3words, the leet quote, the flag](assets/the-hunter/06-solver.png)

## Flag

```
0xV01D{f34r_th3_0ld_bl00d_duke.chest.asks}
```
