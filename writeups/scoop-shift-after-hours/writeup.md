# Scoop Shift - After Hours

**Category:** Reverse Engineering · **Points:** 218 · **Author:** 0xm0n5t3r · 141 solves

A small HTML game where the register shuffles twelve scoops. The shuffle is a fixed list of moves in the page, so the solve is just undoing it.

## Challenge

> At 03:33 AM the register spits out a ticket for three cones. Nobody is standing in line. The printer has shuffled every scoop. Recover the original order from the game file before the last customer reaches the counter.
>
> Enter four flavors per cone from bottom to top. Repeats are allowed. The next cone starts automatically. Press Serve after all twelve choices.

Handout: `scoop-shift-after-hours.html` (13,830 bytes, SHA-256 `b9ad290f…2225`). Three cones of four scoops, four flavors: Blood Berry (1), Bone Cream (2), Toxic Mint (3), Void Grape (4).

![the Scoop Shift - After Hours challenge dialog](assets/scoop-shift-after-hours/01-challenge.png)

## Solution

The game is a single HTML file with its logic inline. The hint button names the two arrays that matter: `spool` (the printer's 12 instructions) and `slip` (the ticket it printed).

```js
const spool=[17,34,48,32,18,64,35,16,49,33,18,32];
const slip=[3,1,4,2,2,4,1,3,1,2,3,4];
```

`printTray(input)` copies your 12 picks and runs every instruction through a `cycle(ids)` helper that rotates the values at those slots. Each instruction is split in two: `p = n % 16`, `i = 4 * p`, and `n >> 4` picks the move:

| n >> 4 | move |
|---|---|
| 1 | rotate the four scoops of cone `p` |
| 2 | rotate the column `[p, p+4, p+8]` |
| 3 | swap the two ends and the two middle scoops of cone `p` |
| 4 | swap the top and bottom row of every cone (`k` ↔ `8+k`) |

`Serve` only checks `printTray(input) == slip`. Every move is a permutation of the 12 slots, so the shuffle is invertible: run the identity tray `[0..11]` through `printTray` to see which input slot ends up in each output slot, then put each `slip` value back into its source slot.

```
2 4 3 3 | 1 1 3 4 | 2 2 1 4
```

Cone 1: Bone Cream, Void Grape, Toxic Mint, Toxic Mint. Cone 2: Blood Berry, Blood Berry, Toxic Mint, Void Grape. Cone 3: Bone Cream, Bone Cream, Blood Berry, Void Grape.

![the game after serving the correct order](assets/scoop-shift-after-hours/02-solved.png)

![solver output](assets/scoop-shift-after-hours/03-solver.png)

### The script

`solve.mjs` is the same trick in Node: run the identity tray through `printTray`, then put the slip back into the source slots.

```js
const spool=[17,34,48,32,18,64,35,16,49,33,18,32];
const slip=[3,1,4,2,2,4,1,3,1,2,3,4];

function printTray(input){
  const tray=input.slice();
  function cycle(ids){let v=tray[ids.at(-1)];for(let j=ids.length-1;j>0;j--)tray[ids[j]]=tray[ids[j-1]];tray[ids[0]]=v}
  for(const instruction of spool){
    const p=instruction%16,i=4*p;
    switch(Math.floor(instruction/16)){
      case 1:cycle([i,i+1,i+2,i+3]);break;
      case 2:cycle([p,p+4,p+8]);break;
      case 3:cycle([i,i+3]);cycle([i+1,i+2]);break;
      case 4:for(let k=0;k<4;k++)cycle([k,8+k]);break;
    }
  }
  return tray;
}

const src = printTray([...Array(12).keys()]);
const input = new Array(12);
for (let pos = 0; pos < 12; pos++) input[src[pos]] = slip[pos];
const out = printTray(input);
console.log('permutation :', JSON.stringify(src));
console.log('input order :', JSON.stringify(input));
console.log('cones       :', [0,1,2].map(c => input.slice(c*4, c*4+4).join(' ')).join('  '));
console.log('printTray   :', JSON.stringify(out), ' == slip ', JSON.stringify(out) === JSON.stringify(slip));
console.log('FLAG: 0xV01D{LAST_ORDER_' + input.join('') + '}');
```

![solve.mjs with each block labelled](assets/scoop-shift-after-hours/04-script.png)

## Flag

```
0xV01D{LAST_ORDER_243311342214}
```
