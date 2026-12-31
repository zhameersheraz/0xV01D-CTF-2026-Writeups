# IDK THE NAME BUT TRY

**Category:** Reverse Engineering · **Difficulty:** Hard · **Points:** 271 · **Author:** Simple0x · 36 solves

A 26 KB Windows console gate, stripped, with the same anti-debug wall as the author's other binaries and a chess theme. The strings are in plain text this time, including 24 decoy flags. The real flag is never stored as a string: `main` builds 32 bytes from a table in `.rdata`, appends `te}`, wraps the result into a 92-character base64 "transcript", and compares each access key byte for byte against the in-memory string.

## Challenge

> IDK THE NAME BUT TRY.
>
> Flag format: `0xV01D{flag_here}`

Handout: `IDK THE NAME BUT TRY.exe` (26,112 bytes, SHA-256 `32fc92e987f65fbd5dc518ee70e301fe0220479d6cf329881a6be697668398bd`): PE32+ x86-64, MinGW-w64 GCC 16.2.0, nine sections, one manifest resource, no exports. No COFF symbols this time; everything below is from the disassembly and `.rdata`.

![the IDK THE NAME BUT TRY challenge dialog](assets/idk-the-name-but-try/01-challenge.png)

## Solution

### What the strings say

Unlike the author's other binaries, this one leaves its messages in plain text:

```
==================================================
             IDK THE NAME BUT TRY
==================================================
A chessboard has 64 squares.
This program has 64 secret bytes.
Three gates, one transcript, zero mercy.

Somewhere a transcript was left behind.
Good luck.

transcript:
<92 characters>

access key (1/3) > 
```

`.rdata` also holds 24 complete flags at `0x140005d50` to `0x140006070`, with their pointers in a table at `0x1400060a0`: `0xV01D{Chess_KnightRider_Decoy_Flag}`, `0xV01D{Chess_CastleLong_NotTheKey}`, `0xV01D{Chess_EnPassant_BaitFlag}`, `0xV01D{Chess_Zugzwang_FakeStaticKey}`, `0xV01D{Chess_FoolsMate_WrongPath}`, and twenty more in the same style. None of them is the answer.

### The gate

`main` is at `0x140003420`. It calls `0x140002a50` once, then `0x140002340`, a chain of seventeen anti-debug checks (debugger DLLs and windows, parent process, PEB `BeingDebugged`, heap flags, ntdll hooks, debug objects, `KUSER_SHARED_DATA`, VEH trap flag and hardware breakpoints, handles, thread, WUDF, timing, cadence). A failure prints `The runtime environment is not suitable for this session.` and returns 2.

Then it builds the flag in memory at `rsp+0x30`, wraps it into the transcript, prints the banner, and runs three rounds of `access key (%d/3) > `. Each line is stripped of trailing CR/LF/space and goes through four checks in this order:

1. `0x140002870`: a decoy mixer. It hashes the input, XORs `0xa5a5a5a5` for every decoy flag the input equals, and writes the result to globals at `0x140009018` and `0x140009020` that nothing reads. Its return value is ignored.
2. `0x1400024e0`: compares the input with each of the 24 decoy flags using the same byte compare as the real check. On a hit it prints `Decoy gate signature recognised. Live session still required.` and the round continues.
3. `0x140002340`: the anti-debug chain again. A failure prints `The session is no longer stable.` and returns 2.
4. `0x1400023f0(input, rsp+0x30)`: `strlen(input) == strlen(target)` and every byte equal. Equal prints a blank line, `Access granted. The board is yours.`, and `session key: %s\n` with the target; anything else prints `Access denied.` and after three misses `Closing the session.`

![the gate: one strcmp, 24 decoys, three rounds](assets/idk-the-name-but-try/02-gate.png)

### The flag: 32 bytes from a table, then `te}`

The SSE block at `0x140003494` looks busy but it is a vectorized byte loop over 32 bytes. The table is at `0x140006180`:

```
84 ef bc fd 11 47 1d 1a 34 da e1 86 97 58 7a 00
30 ce d9 ff 9f b2 44 6d 33 2c ca e0 fb 90 b3 50
```

For `i` from 0 to 31:

```
out[i] = ((29*i + 0x13) & 0xff) ^ table[i] ^ 0xa7
```

The 32 bytes land at `rsp+0x30` and read `0xV01D{chess_staticboard_checkma`. Right after the block, at `0x140003657`, `main` executes `mov dword ptr [rsp+0x50], 0x7d6574`, which puts `te}` and a NUL at `rsp+0x50`. Since `rsp+0x30 + 32 = rsp+0x50`, the string at `rsp+0x30` is the full 35-character flag:

```
0xV01D{chess_staticboard_checkmate}
```

![the flag: 32 bytes from a table, then 'te}'](assets/idk-the-name-but-try/03-flag.png)

### The transcript

The 64 secret bytes in the banner are the flag padded with 29 zeros. The wrap is the same shape as in Zugzwang: a 69-byte blob, then base64.

First, `0x140002520` hashes the 4-byte constant `0x13579bdf`. It decrypts a `0x58`-byte bytecode blob at `0x140005ce0` (LCG seed `0xa1b2c3d4e5f60718`, multiplier `0x5851f42d4c957f2d`, increment `0x14057b7ef767814f`) and checks the FNV-1a-style value `0x4cb181f7` before running it. The VM has four registers, seeds `0x243f6a88`, `0x85a308d3`, `0x13198a2e` and `4`, walks the four bytes of `0x13579bdf` in reverse with xor, multiply, rotate and add, then folds with `* 0x9e3779b1`, `rol 9`, `^ r2`, `^ 0x27d4eb2f`. Result: `H(0x13579bdf) = 0x2527128b`. A `0xbad0bad0` return exits with 2.

The blob is `0x13579bdf` (4 bytes LE), the length `0x23`, then 64 bytes K:

```
K[0] = ror8(ebp0 ^ flag[0] ^ 0x46, 3) + 3
K[i] = ror8(key16[i & 15] ^ buf[i] ^ (0x24 + 0x1d*(i-1))
            ^ byte_i(0x13579bdf) ^ byte_i(ebp), 3) + 0x0e + 0x0b*(i-1)
```

for `i = 1..63`, with `buf = flag + 29 zeros`, `key16 = 9e3779b97f4a7c152c8bd1e351a7660d` at `0x140006160`, and `ebp = 0x2527128b`. Base64 with the standard alphabet at `0x140005c80` gives the transcript:

```
35tXEyPCatxgWx2dolrT8JiuTZzE4CI4TMBDdLwezScA4eQPcoZRK7KVGdDauZveQqezYjTKY0BcV8N6jE9FiPhxfRDa
```

The rotate and the add are invertible per byte, so decoding the 64 bytes gives the flag straight back.

![the transcript: 69 bytes, 92 base64 characters](assets/idk-the-name-but-try/04-transcript.png)

### The script

`solve.py` does the static pass: read the 32-byte table and build the flag, decrypt and verify the `0x58`-byte VM blob, run it on `0x13579bdf`, rebuild the transcript, decode it back to the flag, and list the 24 decoys.

![solve.py: table, flag, VM hash, transcript, decode](assets/idk-the-name-but-try/05-script.png)

The rendered run of `python3 solve.py idk.exe`:

![rendered transcript: solve.py prints the flag, the transcript and the decoded flag](assets/idk-the-name-but-try/06-solver.png)

## Flag

```
0xV01D{chess_staticboard_checkmate}
```
