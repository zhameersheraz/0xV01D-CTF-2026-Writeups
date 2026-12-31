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
