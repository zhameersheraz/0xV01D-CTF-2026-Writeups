# Root - 3

**Category:** Malware Analysis · **Difficulty:** Easy · **Points:** 365 · **Author:** K45W4Ra · 90 solves

`\Device\rootkit` is 15 wide characters: `Length = 0x1E`, `MaximumLength = 0x20`, and the compiler writes both adjacent USHORTs with one DWORD store of `0x20001E`.

## Challenge

> The \Device\rootkit UNICODE_STRING is built inline on the stack: a single DWORD store initializes both its Length and MaximumLength fields at once. What is this immediate in hex?
>
> Answer: your answer should be inside 0xV01D{...}

Handout: the eight Root challenges share one **Challenge data** link, `https://file.kiwi/42166b22#XM60Z3nRCWoDORPxBusXZA`, the rootkit driver the questions walk through. The file.kiwi room now answers **410 Blocked content** (and the old `filekiwi.io` domain 404s), so the driver could not be re-downloaded while writing this; each answer is checked against the public x64 kernel-structure references (Vergilius Project, Microsoft Learn, the mingw-w64 `winnt.h`) and the WinDbg/IDA commands that give the same numbers on a real machine.

![the Root - 3 challenge dialog](assets/root-3/01-challenge.png)

## Solution

`_UNICODE_STRING` is `{ USHORT Length; USHORT MaximumLength; PWSTR Buffer; }`. The two lengths are adjacent, so a single aligned 32-bit store at offset `+0` sets both at once, and the compiler folds the two 16-bit stores into it.

The name `\Device\rootkit` is 15 wide characters: `Length = 15 × 2 = 30 = 0x1E` bytes (no terminator counted), `MaximumLength = (15 + 1) × 2 = 32 = 0x20` (room for the NUL). Packed little-endian into one DWORD: `(MaximumLength << 16) + Length` = `0x0020_001E` = **`0x20001E`**: bytes `1E 00 20 00` in memory, emitted as `mov dword ptr [rsp+20h], 20001Eh` with the buffer pointer stored at `+0x28`.

![the UNICODE_STRING layout and the single DWORD immediate 0x20001E](assets/root-3/02-unicode-string.png)

**Tools.** Vergilius' `_UNICODE_STRING` page (the same layout `dt nt!_UNICODE_STRING` prints) puts `Length` at `+0x0` and `MaximumLength` at `+0x2`, which is why one DWORD store at `+0` covers both. In the disassembly the whole initialisation is `mov dword ptr [rsp+20h], 20001Eh`, followed by the buffer pointer stored at `+0x28`.

![online check: Vergilius Project _UNICODE_STRING page, Length //0x0 and MaximumLength //0x2](assets/root-3/03-tools.png)

## Flag

```
0xV01D{0x20001E}
```

`Length` is the byte count without the NUL; `MaximumLength` includes room for it.
