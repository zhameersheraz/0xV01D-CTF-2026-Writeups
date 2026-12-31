# The Blind Mosaic

**Category:** Misc · **Difficulty:** Hard · **Points:** 290 · **Author:** 0xCicada · 141 solves

A 32×32 nonogram with the picture removed: 32 row clues, 32 column clues and 547 pre-filled patch cells. A memoised line DP plus two rounds of row/column propagation pin all 1024 cells, with no branching, and the result is a 17×17 tile tiled 2×2.

## Challenge

> The museum lost its pattern cards and kept only the measurements. Reassemble the panel from two sets of run lengths and the conservator's point samples.
>
> Flag format: 0xV01D{...}

![the Blind Mosaic challenge dialog](assets/blind-mosaic/01-challenge.png)

Handout: `The Blind Mosaic.zip` (2,644 bytes, SHA-256 `a94ba4e4b7e6676f693874f0caef339a1b6692cea9e2052899ecd91e4948a196`) with two files:

| file | bytes | SHA-256 | what it holds |
| --- | --- | --- | --- |
| `README.md` | 616 | `32fc6fb9…7f2ee21` | the nonogram rules and the flag recipe |
| `measurements.json` | 30,866 | `d4a628bf…297f485` | `rows` (32 clues), `columns` (32 clues), `patches` (547 triples) |

The README gives the rules:

> This is a 32×32 nonogram. Each clue lists lengths of consecutive filled cells, with at least one blank between runs. Row clues run left to right. Column clues run top to bottom. Patches are [row,column,value] and are zero-indexed. The canonical answer is the 1024 characters of the decoded grid, row major, using 1 for filled and 0 for empty. SHA-256 that exact string and use the first 32 lowercase hex digits in `0xV01D{...}`.

## Solution

### The panel

- **32 × 32 grid** = 1024 cells; 32 row clues and 32 column clues (each a list of run lengths of 1s, separated by at least one 0; an empty list is an all-0 line).
- **547 patches** `[row, column, value]`: 267 filled (1) and 280 empty (0). That leaves 477 unknown cells.
- Rows 0, 4, 8, 12, 16, 20, 24 and 28 are fully patched; rows 4 and 21 are empty rows, and columns 6 and 23 are empty columns.

![the panel as given: clues, 547 patches and the unknown cells](assets/blind-mosaic/02-puzzle.png)

### The line solver

For one line (a row or a column) with a clue and some known cells, a small recursion answers "is there a valid filling?":

```
go(i, p):  blocks 0..i-1 are placed, cell p is next
  if i == k:            all remaining cells must be able to be 0
  leave p empty         if p is not a known 1        -> go(i, p+1)
  or start block i at p if the next c cells hold no known 0
                        and a 0 can follow the block  -> go(i+1, p+c+1)
```

Memoised over `(i, p)`, it is a few dozen states per call. Then, for every cell `q`:

- **can_be_1**: set `q` to 1 and ask `go(0, 0)`: is the line still fillable?
- **can_be_0**: set `q` to 0 and ask again.

If only one of the two is possible, the cell is pinned. Apply that to all 32 rows, then all 32 columns, and repeat until nothing changes.

![the line solver: progress per round and row 3 with its six fillings](assets/blind-mosaic/03-line.png)

Row 3 (clue `[9, 7]`, 12 patches) is a good example: exactly 6 fillings survive, the 9-run can start at column 7, 8 or 9 and the 7-run at 24 or 25, so 26 cells agree in all six fillings and are pinned at once, while the 6 banded columns stay open for the crossing columns to decide.

Across the whole grid:

| stage | cells known |
| --- | --- |
| given patches | 547 / 1024 |
| after round 1 (rows, then columns) | 1014 / 1024 |
| after round 2 | **1024 / 1024** |

Because the two rules only ever fix a cell whose value is the same in every valid filling of its line, they are sound; and since they end with every cell fixed, the decoded grid is the **unique** solution. No search or backtracking is needed.

### The mosaic

![the decoded 32×32 grid and its 17×17 tile](assets/blind-mosaic/04-solved.png)

The panel has 506 filled cells and is periodic with period 17 in both directions: rows 17-31 repeat rows 0-14 and columns 17-31 repeat columns 0-14, so the 32×32 panel is a 17×17 tile (144 of 289 cells filled) tiled 2×2 and clipped at 32.

The grid (`#` = 1, `.` = 0):

```
#..##..##..##..###..##..##..##..
.###...###...###..###...###...##
###....#####....####....#####...
........#########........#######
................................
#####........#########........##
.#####....####....#####....####.
...###...###..###...###...###..#
##..##..##..###..##..##..##..###
.##.##..##.##..#..##.##..##.##..
#.#..#..#.##.##.##.#..#..#.##.##
#..#.#.##.#.##.#.#..#.#.##.#.##.
.#.#.#.#.##.#.#.#.#.#.#.#.##.#.#
#.##.#.#.#.#.#.#.#.##.#.#.#.#.#.
#.#.##.#.#..#.#.##.#.##.#.#..#.#
.##.#..#..#.##.##.##.#..#..#.##.
##.##..##.##..#..##.##..##.##..#
#..##..##..##..###..##..##..##..
.###...###...###..###...###...##
###....#####....####....#####...
........#########........#######
................................
#####........#########........##
.#####....####....#####....####.
...###...###..###...###...###..#
##..##..##..###..##..##..##..###
.##.##..##.##..#..##.##..##.##..
#.#..#..#.##.##.##.#..#..#.##.##
#..#.#.##.#.##.#.#..#.#.##.#.##.
.#.#.#.#.##.#.#.#.#.#.#.#.##.#.#
#.##.#.#.#.#.#.#.#.##.#.#.#.#.#.
#.#.##.#.#..#.#.##.#.##.#.#..#.#
```

The canonical 1024-character string (row major, 1 = filled, 0 = empty):

```
1001100110011001110011001100110001110001110001110011100011100011111000011111000011110000111110000000000011111111100000000111111100000000000000000000000000000000111110000000011111111100000000110111110000111100001111100001111000011100011100111000111000111001110011001100111001100110011001110110110011011001001101100110110010100100101101101101001001011011100101011010110101001010110101100101010101101010101010101011010110110101010101010101101010101010101011010100101011010110101001010110100100101101101101001001011011011001101100100110110011011001100110011001100111001100110011000111000111000111001110001110001111100001111100001111000011111000000000001111111110000000011111110000000000000000000000000000000011111000000001111111110000000011011111000011110000111110000111100001110001110011100011100011100111001100110011100110011001100111011011001101100100110110011011001010010010110110110100100101101110010101101011010100101011010110010101010110101010101010101101011011010101010101010110101010101010101101010010101101011010100101
```

### Verification

`verify.py` re-checks the decoded grid from scratch: run lengths of every row and column against the clues, every patch, and the hash. It also tests the line DP against brute-force enumeration on 500 random short lines (all agree), so the pruning in `go(i, p)` is not hiding a filling.

```
patches  : 547 / 547 match
rows     : 32 / 32 match
columns  : 32 / 32 match
sha256   : 0beb089d49cd286870310d87a5a9a119352b1ef97aee34b20b32c2c6ac053587
flag     : 0xV01D{0beb089d49cd286870310d87a5a9a119}
line solver vs brute force: 500 / 500 random lines agree
```

### The script

`solve.py` loads `measurements.json`, runs the line DP and the two propagation rounds, asserts that every cell is pinned, writes the 1024-character string and hashes it.

![solve.py: line DP → row/column propagation → 1024 characters → SHA-256 → flag](assets/blind-mosaic/05-script.png)

```
$ python solve.py
known cells: 1024 / 1024
filled     : 506 of 1024
sha256     : 0beb089d49cd286870310d87a5a9a119352b1ef97aee34b20b32c2c6ac053587
flag       : 0xV01D{0beb089d49cd286870310d87a5a9a119}
$ python verify.py
patches  : 547 / 547 match
rows     : 32 / 32 match
columns  : 32 / 32 match
sha256   : 0beb089d49cd286870310d87a5a9a119352b1ef97aee34b20b32c2c6ac053587
flag     : 0xV01D{0beb089d49cd286870310d87a5a9a119}
line solver vs brute force: 500 / 500 random lines agree
```

![rendered transcript: solve.py, verify.py](assets/blind-mosaic/06-solver.png)

## Flag

```
0xV01D{0beb089d49cd286870310d87a5a9a119}
```
