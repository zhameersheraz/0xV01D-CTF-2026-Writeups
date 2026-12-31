# The Maze

**Category:** Reverse Engineering · **Difficulty:** Medium · **Points:** 296 · **Author:** 0xV01D · 102 solves

A tiny maze binary. WASD walks a 17×17 grid stored in `.data`, and the flag is the first 30 moves XORed with a 30-byte blob that sits right before the grid.

## Challenge

> They put you in a maze and said the exit holds a secret.
> Thing is, the walls already know the way out.
> You just have to learn to read them.
>
> Flag format: V01D{...}

Handout: `maze` (14,864 bytes, SHA-256 `e8490e6ef24b9ce3b0a3f87730232831210f3b12f3434913b6ba3387df5a533a`), a small stripped 64-bit ELF.

![the The Maze challenge dialog](assets/the-maze/01-challenge.png)

## Solution

`main` is short. It scans a 17×17 grid in `.data` (at `0x4080`) for `S`, prints `Enter your moves (WASD): `, reads one line and walks it: `W`/`S` move the row, `A`/`D` move the column, anything that leaves the grid or lands on `#` prints `You hit a wall or got lost. Try again!`. When the input runs out, the current cell has to be `E`.

At `E` it checks the length (`<= 29` gives `So close...`), then prints `You escaped! Flag: ` and, for `i` in `0..29`, the byte `blob[i] ^ moves[i]`, where `blob` is the 30 bytes at `0x4060`.

The grid is a tree (127 open cells joined by 126 corridors), so there is exactly one path from `S` `(1,1)` to `E` `(15,15)`: 68 moves. A BFS gives the moves, and the first 30 of them XORed with the blob give the flag.

![the 17x17 maze, the path, and the first 30 moves](assets/the-maze/02-maze.png)

### The script

`solve.py` reads the blob and the grid straight out of `.data`, runs a BFS from `S`, rebuilds the moves from `E` backwards, and XORs the first 30 with the blob.

```python
import sys
from collections import deque

from elftools.elf.elffile import ELFFile

BIN = sys.argv[1] if len(sys.argv) > 1 else "maze"
BLOB_ADDR, MAZE_ADDR, SIZE = 0x4060, 0x4080, 17

elf = ELFFile(open(BIN, "rb"))
data = elf.get_section_by_name(".data")
mem = data.data()
base = data["sh_addr"]
blob = mem[BLOB_ADDR - base:BLOB_ADDR - base + 30]
grid = [mem[MAZE_ADDR - base + r * SIZE:MAZE_ADDR - base + (r + 1) * SIZE].decode() for r in range(SIZE)]

for r in range(SIZE):
    for c in range(SIZE):
        if grid[r][c] == "S":
            start = (r, c)
        if grid[r][c] == "E":
            exit_ = (r, c)

prev = {start: None}
q = deque([start])
while q:
    cur = q.popleft()
    if cur == exit_:
        break
    r, c = cur
    for ch, (dr, dc) in (("W", (-1, 0)), ("A", (0, -1)), ("S", (1, 0)), ("D", (0, 1))):
        nr, nc = r + dr, c + dc
        if 0 <= nr < SIZE and 0 <= nc < SIZE and grid[nr][nc] != "#" and (nr, nc) not in prev:
            prev[(nr, nc)] = (cur, ch)
            q.append((nr, nc))

moves = []
cur = exit_
while prev[cur] is not None:
    cur, ch = prev[cur]
    moves.append(ch)
moves = "".join(reversed(moves))
flag = "".join(chr(blob[i] ^ ord(moves[i])) for i in range(30))

print(f"maze {SIZE}x{SIZE}: S at {start}, E at {exit_}")
print(f"moves ({len(moves)}): {moves}")
print(f"flag : {flag}")
```

![solve.py with each block labelled](assets/the-maze/03-script.png)

The handout is a Linux ELF and this box is Windows, so the binary itself was run under a small unicorn harness (`run.py`) that feeds it a move string and prints what it would print. The transcript below is rendered from that run.

![rendered transcript: solve.py prints the flag, the binary accepts the path, a wrong move gets the wall message](assets/the-maze/04-solver.png)

The XOR needs the move string, and the move string only exists after solving the maze, which a decompiler or CyberChef can't do. Once the first 30 moves are out, the last step is one CyberChef operation: `XOR` the 30 move characters with the 30-byte blob as a hex key.

![CyberChef: XOR of the first 30 moves with the 30-byte blob gives the flag](assets/the-maze/05-cyberchef.png)

## Flag

```
V01D{1_4m_n0t_4_r4t_1n_4_m4z3}
```
