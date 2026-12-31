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
