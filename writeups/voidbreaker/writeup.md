# VOIDBREAKER

**Category:** Reverse Engineering · **Difficulty:** Hard · **Points:** 269 · **Author:** 0xCicada · 155 solves

A 29 KB Windows breakout clone whose VOID CORE has 2,147,483,647 hit points. The HP lives twice in `.bss` under two XOR masks with a tamper check, and a one-hit core makes the game XTEA-decrypt its own flag.

## Challenge

> The VOID CORE has 2,147,483,647 hit points. Find a way to breach it in this self-contained Windows game.
>
> Flag format: `0xV01D{flag_here}`

Handout: `voidbreaker.exe` (29,696 bytes, SHA-256 `01485c019b6d6532e16e06c37752e48cb5d53d304531c5644e0a80c86e9adfdb`): PE32+ x86-64, MinGW-w64 GCC 14.2.0, 11 sections, no resources, no exports; GDI32/USER32 plus the UCRT.

![the VOIDBREAKER challenge dialog](assets/voidbreaker/01-challenge.png)

## Solution

### The game

It runs as a plain 820 × 620 GDI window and it is breakout: 66 bricks in a 6 × 11 grid (64 × 22 px, 1 HP, 100 points each), a 120 × 16 paddle at y = 580, a radius-8 ball. Space (or a click) launches; the arrow keys or the mouse move the paddle. Row 3, column 5 is a yellow brick labelled `VOID`: the core.

Cells are 32-byte structs at `0xb100`: `int x, y, w, h, hp, alive, is_core, colour`. The core is index 38 at (378, 148) with `is_core = 1`. The HUD line `VOID CORE 0x20C8A620` is the raw dword at `[0xb0ac]`, not the HP.

![the game as shipped: HUD, core brick, grid](assets/voidbreaker/02-game.png)

### Core HP: two XOR copies, compared on every hit

`0x16D0` (init) writes the same number twice: `[0xb0ac] = 0x20C8A620`, `[0xb0a8] = 0x6478CA6C`. They decode with two different masks (`^ 0x5F3759DF` and `^ 0x1B873593`) and both give `0x7FFFFFFF`, the 2,147,483,647 from the description.

The core hit handler at `0x2A34` decodes both copies and compares them before touching anything:

- equal → `HP -= 1`, re-encode `(HP-1)` with both masks, write both back; score += 1; if the new HP is 0, `core.alive = 0` and `[0xb0d8] = 1` (breached), which runs the vault on the next frame;
- different → `[0xb0a4] = 1`, the HUD shows `TAMPER DETECTED -- CORE RESEALED` for 2.2 s, both copies are reset to `0x7FFFFFFE` (HUD `0x20C8A621`), score += 1, and the core stays alive.

![core HP: init, hit handler, tamper path](assets/voidbreaker/03-core.png)

The check is real: with only the `[0xb0ac]` copy patched to 1, the first hit on the core at t = 37.8 s did exactly that: no breach, no flag, core resealed to `0x7FFFFFFE`.

![one copy patched: TAMPER DETECTED -- CORE RESEALED](assets/voidbreaker/04-tamper.png)

### The patch: one hit point, in both copies

Two 4-byte immediates in the init routine (`rva 0x17D9` / `0x17E3`, file `0x0BD9` / `0x0BE3`) hold `0x7FFFFFFF ^ mask`. Change both to `1 ^ mask` and the core is born with 1 HP:

| file | rva | before | after | decodes to |
| --- | --- | --- | --- | --- |
| `0x0BD9` | `0x17D9` | `20 A6 C8 20` (`0x20C8A620`) | `DE 59 37 5F` (`0x5F3759DE`) | `0x5F3759DE ^ 0x5F3759DF = 1` |
| `0x0BE3` | `0x17E3` | `6C CA 78 64` (`0x6478CA6C`) | `92 35 87 1B` (`0x1B873592`) | `0x1B873592 ^ 0x1B873593 = 1` |

Because both copies are changed consistently, the compare at `0x2A4B` stays quiet and the HUD reads `VOID CORE 0x5F3759DE`.

![the patch: both immediates, before and after](assets/voidbreaker/05-patch.png)

Equally valid: `0x2A53 sub eax, 1` → `31 C0 90` (`xor eax, eax ; nop`, file `0x1E53`), or `0x2A74 jg 0x2CBA` → six NOPs (file `0x1E74`). All of them leave the vault, its key and the breach branch alone.

### Breach

A small paddle bot plays `voidbreaker_1hp.exe`: it reads the ball's x/y and velocity from the process, predicts where the ball will land at y = 575 (reflecting off the side walls), posts `WM_MOUSEMOVE` so that the bounce (`vx = (ball - (paddle + 60)) / 60 * 7`) aims at the core centre (410, 159), and presses space to launch.

![voidbreaker_1hp.exe at start: HUD reads 0x5F3759DE, the core has 1 HP](assets/voidbreaker/06-patched.png)

At t = 33.9 s the ball touched the core: HP 1 → 0, score 1700 (17 bricks), lives 3, and the game itself painted the flag.

![the breach: the game decrypts its vault and prints the flag](assets/voidbreaker/07-breached.png)

### The vault: XTEA-32

The breach flag sends `0x2A91` to work before the next physics step:

- key: 16 bytes at `.rdata 0x6220` → four big-endian dwords `24BB1948 3FB99A71 C9E51B63 76AC2BE4` (stored at `0xBA20`);
- ciphertext: 40 bytes at `.rdata 0x6180`, five 8-byte blocks, each read as two big-endian dwords `v0`, `v1`;
- XTEA-32 decryption with `s = 0xC6EF3720`, `s += 0x61C88647` after the `v1` half-round, and `key[(s >> 11) & 3]` / `key[s & 3]`;
- each plaintext block is written as `be32(v0)` then `be32(v1)`;
- the 40th byte is the pad count: `0x04`, so the first 36 bytes are copied to `0xB980`, `[0xB960] = 1`, `[0xB0D0] = 1`, and `0x1980` draws them in green at (110, 320).

![the vault: key, five blocks, XTEA round function, padded flag](assets/voidbreaker/08-xtea.png)

The five plaintext blocks read `0xV01D{c`, `0r3_br34`, `ch_n0_c0`, `d3_t00_d`, `33p}` + `04 04 04 04`:

```
0xV01D{c0r3_br34ch_n0_c0d3_t00_d33p}
```

### The script

`solve.py` does the static version: read the key and ciphertext through the PE section table, XTEA-32 decrypt, strip the pad.

![solve.py: PE -> key + ciphertext -> XTEA-32 -> strip pad -> flag](assets/voidbreaker/09-script.png)

The rendered transcript of `python3 solve.py voidbreaker.exe`:

![rendered transcript: solve.py prints the flag](assets/voidbreaker/10-solver.png)

## Flag

```
0xV01D{c0r3_br34ch_n0_c0d3_t00_d33p}
```
