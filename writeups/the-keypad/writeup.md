# The Keypad

**Category:** Reverse Engineering · **Difficulty:** Easy · **Points:** 492 · **Author:** 0xV01D · 4 solves

A tiny keypad binary that only ever says "Wrong Password". The whole check is one XOR with `0x42`.

## First submit

The first time I sent `0xV01D{X0r_1s_r3vers1ble}` the platform answered `Flag rejected. Case remains open.` even though the string was already right: it is the 23 characters `keypad` accepts plus the `0x` prefix the dialog asks for. Same flag, submitted again, went through.

![first submit rejected with Flag rejected. Case remains open.](assets/the-keypad/05-rejected.png)

## Challenge

> It tells you when you're wrong.
>
> It never tells you why.
>
> Flag format: 0xV01D{...}

Handout: `keypad` (16,272 bytes, SHA-256 `1bc6bbbd…8659`). It waits at an `Enter The Secret :` prompt.

![The Keypad challenge dialog](assets/the-keypad/01-challenge.png)

## Solution

`keypad` is a small 64-bit ELF and it is not stripped, so `main` sits at `0x1189`. It reads your line, strips the newline, and checks `strlen(input) == 23`. Then it walks the input byte by byte and compares `input[i] ^ 0x42` against a 23-byte table it builds on the stack from three `movabs` immediates. One mismatch sets the ok flag to 0 and prints "Wrong Password".

![main's check: length 23, then input[i] ^ 0x42 == table[i]](assets/the-keypad/02-check.png)

Nothing to brute force: XOR is its own inverse, so the input is just `table[i] ^ 0x42`. The table is three little-endian qwords stored at `[rbp-0x70]`, `[rbp-0x68]` and `[rbp-0x61]`. The third store starts at index 15, so it overlaps one byte of the second qword and the 23-byte table ends at index 22:

```
14727306391a72301d73311d30713427303173202e273f
```

### CyberChef

The quick way: paste the table into CyberChef, add `From Hex` and `XOR` with key `42` (hex, Standard). The output is the flag.

![CyberChef: From Hex then XOR 0x42 gives the flag](assets/the-keypad/03-cyberchef.png)

### Terminal

Same XOR in a short `solve.py`, then the binary to check it. It expects the 23-char `V01D{...}` part and prints it back; adding the `0x` from the challenge format gives the submission.

The handout is a Linux ELF and this box is Windows, so I ran the check under a small unicorn harness; the transcript below is rendered from that run.

![rendered transcript: solve.py prints the flag, keypad accepts it, a one-letter change gets Wrong Password](assets/the-keypad/04-verify.png)

### The script

The part of `solve.py` that derives the flag (the rest of the file is the unicorn harness used for the terminal run).

```python
import struct
import sys

from elftools.elf.elffile import ELFFile

BIN = "keypad"

Q1 = 0x30721A3906737214
Q2 = 0x273471301D31731D
Q3 = 0x3F272E2073313027
KEY = 0x42
LEN = 0x17

def target_bytes():
    buf = bytearray(24)
    buf[0:8] = struct.pack("<Q", Q1)
    buf[8:16] = struct.pack("<Q", Q2)
    buf[15:23] = struct.pack("<Q", Q3)
    return bytes(buf[:LEN])

def derive():
    return bytes(b ^ KEY for b in target_bytes()).decode()
```

![the table from three qwords and the XOR, block by block](assets/the-keypad/06-script.png)

## Flag

```
0xV01D{X0r_1s_r3vers1ble}
```
