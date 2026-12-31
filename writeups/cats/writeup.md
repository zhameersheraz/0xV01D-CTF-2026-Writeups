# cats ;)

**Category:** Misc · **Difficulty:** Hard · **Points:** 278 · **Author:** 0xCicada · 148 solves

The fourth handout on the same arcade engine, now in its `cats` mode: Kitten's terminal, six questions, eight evidence text files, and a `checks` array of six SHA-256 hashes. Everything is data in `case.js`; each answer can be confirmed offline against `checks[i]` before it is typed.

## Challenge

> The cat shelter’s breakfast relay rang at the wrong time. Kitten has six questions, a fondness for blankets and a very strong opinion about forged breakfast logs.
>
> Flag format: 0xV01D{...}

![the cats ;) challenge dialog](assets/cats/01-challenge.png)

Handout: `cats ;).zip` (11,388 bytes, SHA-256 `2918b0ab7398d5370eeb10217c02470957bf7061564bb45d0b585880ac9d1133`) with the same six local files as the other arcade challenges:

| file | bytes | what it does |
| --- | --- | --- |
| `README.md` | 443 | how to play: open index.html, type `help` |
| `case.js` | 4,069 | `type: "cats"`: 6 rooms, 6 cases, 8 evidence files, 6 checks |
| `engine.js` | 4,745 | `Arcade`: `proof()` = SHA-256 hex, `flag()` = `0xV01D{first 32 hex}` (identical to the other arcade handouts) |
| `index.html` | 1,948 | the page (identical) |
| `ui.js` | 10,218 | the Kitten terminal: `help look visit ls cat case answer pet clear reset` (identical) |
| `ui.css` | 5,202 | styling (identical) |

The README:

> Open index.html, then type help. Kitten gives six questions in order. The Evidence panel opens files in the terminal. The terminal also accepts ls, cat <file>, visit <room>, answer <value>, and pet.

## Solution

### What the page does

`ui.js` in `cats` mode runs a tiny shell. `case` prints `data.cases[stage]`; `answer <value>` computes

```js
const pass = await Arcade.proof("kitten-check:" + [...attempts, arg].join(":"));
if (pass !== checks[stage]) { line("Kitten tilts her head. That doesn't fit the evidence.", "error"); break; }
```

and, after the sixth correct answer,

```js
receipt.textContent = await Arcade.flag(attempts.join(":"));
```

So `checks[i] = SHA-256("kitten-check:" + a1 + ":" + … + a_{i+1})`, and the flag is `0xV01D{ SHA-256(a1:a2:a3:a4:a5:a6)[:32] }`. The six questions themselves, the room hints and the eight evidence files are all plain strings in `case.js`:

![the eight evidence files inside case.js, with the decisive lines highlighted](assets/cats/02-evidence.png)

### The deduction chain

![the deduction chain: six answers, each one selecting the evidence for the next](assets/cats/03-chain.png)

**Q1: Which CLEAN camera recorded the 07:20 shelter event?**
`clocks.txt` gives local-minus-shelter offsets, so shelter = local − offset:

| camera | local | status | offset | shelter |
| --- | --- | --- | --- | --- |
| loft-1 | 07:27 | DIRTY | +7 | 07:20 |
| hall-2 | 07:16 | CLEAN | −4 | **07:20** |
| pantry-3 | 07:24 | CLEAN | +2 | 07:22 |
| step-4 | 07:30 | CLEAN | +11 | 07:19 |

`loft-1` also lands on 07:20 but is DIRTY. Answer: **`hall-2`**.

**Q2: What callsign do hall-2's ANIMAL paw symbols spell?**
`alphabet.txt`: `:3=m  <3=o  ^_=t  .:=h  ()=a  ==r  !_=s  **=e`. `paws.txt` has two rows for hall-2: the STAFF row `== ()` (= `ra`, ignored) and the ANIMAL row `:3 <3 ^_ .:` = `m o t h`. Answer: **`moth`**.

**Q3: Which route does that callsign authorize?**
`dispatch.txt` has `moth canceled shelf -> tunnel -> porch` and `moth verified loft -> steps -> sink`. Answer: **`loft-steps-sink`**.

**Q4: What is the blanket token?**
`blankets.txt` labels that say "ANIMAL linked to verified route", read in route order `loft`, `steps`, `sink`: `loft:match [k]`, `steps:match [4]`, `sink:match [q]` (the two `:archive` rows are rejected samples). Answer: **`k4q`**.

**Q5: Which bowl was used at shelter time 07:20 by that token?**
`bowls.txt` rows with token `k4q`: `b17` (loft-1 07:28 → shelter 07:21) and `b84` (pantry-3 07:22 → shelter **07:20**). `b91` has token `q4k`, `b99` has `k4p`. Answer: **`b84`**.

**Q6: Who was marked SAFE for that bowl?**
`rescued.txt`: `b84 WAITING buttons`, then `b84 SAFE pipsqueak`. Answer: **`pipsqueak`**.

The six answers in order, joined with colons:

```
hall-2:moth:loft-steps-sink:k4q:b84:pipsqueak
```

### The checks

Each step is confirmed against `case.js`'s `checks[i]` by hashing `"kitten-check:"` plus the answers so far:

![the six checks: hash input, SHA-256 prefix, matching case.js check, and the final receipt](assets/cats/04-checks.png)

| i | answer | hash input | SHA-256 (first 16) | case.js |
| --- | --- | --- | --- | --- |
| 0 | `hall-2` | `kitten-check:hall-2` | `580ac0317ca7256b` | `checks[0]` = `580ac0317ca7256b…` ✓ |
| 1 | `moth` | `kitten-check:hall-2:moth` | `2f778fb8053094a3` | `checks[1]` = `2f778fb8053094a3…` ✓ |
| 2 | `loft-steps-sink` | `kitten-check:hall-2:moth:loft-steps-sink` | `b69eaa6024ac6ca8` | `checks[2]` = `b69eaa6024ac6ca8…` ✓ |
| 3 | `k4q` | `…:k4q` | `2460a685738a3bf6` | `checks[3]` = `2460a685738a3bf6…` ✓ |
| 4 | `b84` | `…:b84` | `9c875cd0f2fb60e5` | `checks[4]` = `9c875cd0f2fb60e5…` ✓ |
| 5 | `pipsqueak` | `…:pipsqueak` | `b7ec369ac1d280bc` | `checks[5]` = `b7ec369ac1d280bc…` ✓ |

Final receipt: `SHA-256("hall-2:moth:loft-steps-sink:k4q:b84:pipsqueak")` = `de45ad14d494a0556c1058cd042fcd8fb94dbead5b4320e2e1e2ed9a506c171c`, first 32 hex digits → `0xV01D{de45ad14d494a0556c1058cd042fcd8f}`.

### Validating in the game

`index.html` was opened in headless Chromium and the six answers typed at the `kitten@desk` prompt: after `answer pipsqueak` the log reads `Kitten: nice work. 6/6 checks complete.`, the kitten says "Breakfast is safe. I knew you could do it.", the status is `Case closed. Your flag is ready.` and the receipt is `0xV01D{de45ad14d494a0556c1058cd042fcd8f}`.

![the real page after the six answers: 6/6 checks complete and the receipt](assets/cats/05-replay.png)

### The script

`solve.py` parses `case.js`, performs the six lookups (clocks → paws → dispatch → blankets → bowls → rescued), verifies all six `checks[i]` hashes and prints the flag.

![solve.py: six lookups → six check hashes → answers joined → SHA-256 → flag](assets/cats/06-script.png)

```
$ python solve.py
check 1  hall-2           OK
check 2  moth             OK
check 3  loft-steps-sink  OK
check 4  k4q              OK
check 5  b84              OK
check 6  pipsqueak        OK
all six checks: True
joined: hall-2:moth:loft-steps-sink:k4q:b84:pipsqueak
flag: 0xV01D{de45ad14d494a0556c1058cd042fcd8f}
```

![rendered transcript: solve.py](assets/cats/07-solver.png)

## Flag

```
0xV01D{de45ad14d494a0556c1058cd042fcd8f}
```
