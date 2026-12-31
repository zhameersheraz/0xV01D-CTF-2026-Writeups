# Zugzwang

**Category:** Reverse Engineering · **Difficulty:** Easy · **Points:** 487 · **Author:** Simple0x · 3 solves

A 68 KB Windows console gate that will not start under a debugger. It prints a 92-character base64 "transcript", asks for three access keys, and judges each one with three small VM hashes. Two of the hashes lead into endless fake progress loops, the third prints a session key. The session key is sitting in `.rdata` in plain text, and the transcript is the same key wrapped in a 69-byte blob. The flag is that key.

## Challenge

> 1 move = 1 win
>
> Flag format: `0xV01D{flag_here}`

Handout: `Zugzwang.exe` (68,826 bytes, SHA-256 `a449db464f40075fb21c70c9ced0e0dd512638e3a6ddcfa1e968b2db5634d5a7`): PE32+ x86-64, MinGW-w64 GCC 16.2.0, nine sections, one manifest resource, no exports. The COFF symbol table is intact: 1488 symbols and the source file name `zugzwang_gate.c`.

![the Zugzwang challenge dialog](assets/zugzwang/01-challenge.png)

## Solution

### Symbols

The symbol table hands over the layout. `main` is at `0x140003c20`. Three VM runners (`zz_vm0_run` at `0x140001450`, `zz_vm1_run` at `0x140001850`, `zz_vm2_run` at `0x140001e80`), a string decryptor (`zz_str_decode` at `0x140002110`), output helpers (`zz_puts`, `zz_fputs`, `zz_printf2`), two stage loops (`zz_stage_a` at `0x140002f80`, `zz_stage_b` at `0x140002f20`), a wall of anti-debug checks under `session_is_stable` (`0x1400030b0`), and the data: `zz_lattice` at `0x1400064d0`, `ZZ_STATIC_SESSION_KEY` at `0x1400064e0`, `ZZ_IMAGE_POOL` at `0x140006500`, `ZZ_SPOOL` at `0x140007d60`, `ZZ_SREF` at `0x1400087c0`.

`ZZ_STATIC_SESSION_KEY` is plain ASCII: `0xV01D{zugzwang_statickey_pawn}`. The 16 bytes before it are `zz_lattice`, and the 977 bytes after it (`ZZ_IMAGE_POOL`) are random filler that nothing references.

### Strings

`ZZ_SREF` is a table of 130 16-byte entries: `u32 offset` into `ZZ_SPOOL`, `u16 length`, `u16 wide` (0 = ASCII, 1 = UTF-16LE), `u64 seed`. `zz_str_decode` sets `state = seed ^ 0xa5d39c7b1e4f6082` and, per byte, `state = state * 0x5851f42d4c957f2d + 0x14057b7ef767814f`; the plain byte is `(state >> 56) ^ cipher[offset + i]`.

The table holds the banner, the prompts `access key (1/3) > `, `access key (2/3) > `, `access key (3/3) > `, `alignment: %u%% / %u%%`, `Checkmate. The position was yours all along.`, `session key: `, `Access denied.`, `Closing the session.`, the two loop captions `calibrating final gate %u... %u%%` and `unwrapping layer %u... %u%%`, the anti-debug module and window names, and a pile of decoys: twenty chess terms, a 57-character base58-ish alphabet, and the pieces `0xV01D{Zugzwang_`, `_`, `}`. None of the decoy strings is referenced by code.

### The gate

`main` first calls `session_is_stable`, a chain of seventeen checks: debugger DLLs, debugger windows, parent process, PEB `BeingDebugged`, heap flags, ntdll export hooks, debug objects, `KUSER_SHARED_DATA` debugger flags, trap flag and hardware breakpoints through VEH, handle probes, thread and API checks, WUDF, timing, and a final cadence check. Any failure prints `The runtime environment is not suitable for this session.` and returns 2. The checks are not the puzzle; the hashes are.

![the gate: three hashes, two loops, one session key](assets/zugzwang/02-gate.png)

### Three VM hashes

Each runner decrypts its own bytecode with the same LCG and verifies an FNV-1a-style checksum (the `eax` after the last XOR, not the final hash) before executing it:

| runner | bytecode RVA | size | LCG seed | FNV check |
| --- | --- | --- | --- | --- |
| `zz_vm1_run` (H1) | `0x68d1` | `0x6c4` | `0x91a2b3c4d5e6f708` | `0x84bdd196` |
| `zz_vm0_run` (H2) | `0x7148` | `0x67` | `0x0f1e2d3c4b5a6978` | `0xe7df1438` |
| `zz_vm2_run` (H3) | `0x6f95` | `0x2e` | `0x7766554433221100` | `0x7d01f0a7` |

`zz_vm1_run` is a stack VM with eight locals, a 64-dword stack and about twenty opcodes; its `0x6c4` bytes implement a 32-bit hash H1: four state words seeded with `0x243f6a88`, `0x85a308d3`, `0x13198a2e`, `0x03707344`, a reverse byte loop that mixes each byte with multiply, rotate and XOR, then about sixty straight-line mixing steps and a final fold. `zz_vm0_run` and `zz_vm2_run` are smaller register VMs; they implement two simpler byte-wise hashes, H2 and H3.

![the three VMs and their targets](assets/zugzwang/03-hashes.png)

Applied to the static session key:

- `H1(static) = 0x0049c168`
- `H2(static) = 0xa981dd06`, trap A target `H2(static) ^ 0x5a5a5a5a = 0xf3db875c`
- `H3(static) = 0x92bc6b31`, trap B target `H3(static) ^ 0xa5a5a5a5 = 0x3719ce94`

### The transcript

Before the prompts, `main` builds a 69-byte blob: the little-endian constant `0x31415926`, the key length `0x1f`, then 64 bytes K:

```
K[i] = rol8(static[i] ^ zz_lattice[i & 15] ^ (0x0b + 0x11*i)
            ^ byte_i(0x31415926) ^ byte_i(H1(0x31415926)), 3) + (5 + 7*i)
```

where `static[i] = 0` for `i >= 31`, `byte_i(x)` is byte `i & 3` of the little-endian value, everything is mod 256, and `H1(0x31415926) = 0xfdae6961`. Base64 of that blob is the 92-character transcript the program prints:

```
JllBMR++3fMiOkR1POQLWVrsrCVymKxcM+w94CTzOpj6a5zAXB7/RISSQanqKiMJ5NJ4yU0O7DR1gjGa2hsT+tTHaLo9
```

The blob is 4 + 1 + 64 bytes and the wrap is invertible byte by byte, so the transcript is just `ZZ_STATIC_SESSION_KEY` in a different coat: decode the 64 bytes, undo the rotate and the add, and the same 31 characters come out.

![the transcript blob and the wrap](assets/zugzwang/04-transcript.png)

### The three branches

Each of the three rounds reads a line, strips trailing CR/LF/space, re-runs `session_is_stable`, then evaluates all three hashes on the input in this order:

1. `H2(input) == 0xf3db875c` -> `zz_stage_a`: loops forever printing `calibrating final gate %u... %u%%` and sleeping 700 ms between lines.
2. `H3(input) == 0x3719ce94` -> `zz_stage_b`: loops forever printing `unwrapping layer %u... %u%%`.
3. `H1(input) == 0x0049c168` -> prints `Checkmate. The position was yours all along.`, then `session key: ` and `ZZ_STATIC_SESSION_KEY`; returns 0.

Anything else prints `alignment: %u%% / %u%%`, where the two numbers are `100 - popcount(H2(input) ^ 0xf3db875c) * 100 / 32` and `100 - popcount(H3(input) ^ 0x3719ce94) * 100 / 32`, then `Access denied.`; three misses end with `Closing the session.`

The alignment line is the zugzwang: it measures how close the input is to the two trap hashes, never to the win hash, so it cannot guide you toward `0x0049c168`. The static key is a preimage of `0x0049c168`, so it takes the third branch and prints the session key. The win check is only a 32-bit hash compare: any other collision with `0x0049c168` would pass too, and would still print the same static session key.

The flag is that key.

### The script

`solve.py` does the static pass: parse the PE and the COFF symbols, decrypt `ZZ_SREF` and `ZZ_SPOOL`, decrypt and check the three VM blobs, run the VMs on the static key, rebuild the transcript blob, and print the key.

![solve.py: symbols, strings, VM blobs, hashes, transcript, flag](assets/zugzwang/05-script.png)

The rendered run of `python3 solve.py Zugzwang.exe`:

![rendered transcript: solve.py prints the hashes, the transcript and the flag](assets/zugzwang/06-solver.png)

## Flag

```
0xV01D{zugzwang_statickey_pawn}
```
