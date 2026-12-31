# Root - 7

**Category:** Malware Analysis · **Difficulty:** Easy · **Points:** 398 · **Author:** K45W4Ra · 69 solves

Process termination compares the `EPROCESS.Protection` byte of caller and target, not the caller's privileges, so `SeDebugPrivilege` does not help against a higher-protected process.

## Challenge

> After the write, an administrator holding SeDebugPrivilege still cannot terminate the caller. The termination path never consults the privilege array. What does it compare instead?
>
> Answer: your answer should be inside 0xV01D{...}

Handout: the eight Root challenges share one **Challenge data** link, `https://file.kiwi/42166b22#XM60Z3nRCWoDORPxBusXZA`, the rootkit driver the questions walk through. The file.kiwi room now answers **410 Blocked content** (and the old `filekiwi.io` domain 404s), so the driver could not be re-downloaded while writing this; each answer is checked against the public x64 kernel-structure references (Vergilius Project, Microsoft Learn, the mingw-w64 `winnt.h`) and the WinDbg/IDA commands that give the same numbers on a real machine.

![the Root - 7 challenge dialog](assets/root-7/01-challenge.png)

## Solution

The kernel's termination path does not ask whether the caller holds `SeDebugPrivilege`. It compares the caller's `EPROCESS.Protection` with the target's. `Protection` is a single byte (`PS_PROTECTION`): `Type` in bits 0-2 (0 None, 1 Light, 2 Full), `Audit` in bit 3, `Signer` in bits 4-7 (0 None, 1 Authenticode, 2 CodeGen, 3 Antimalware, 4 Lsa, 5 WinTcb, 6 WinSystem, 7 App).

If the target's protection level is higher than the caller's, the request fails with `STATUS_ACCESS_DENIED`: the privilege array is never consulted, so an administrator token with `SeDebugPrivilege` is treated like any other unprotected caller against, say, a WinTcb-protected process (`0x61`).

The field compared is **`Protection`** (`EPROCESS.Protection`).

![PS_PROTECTION byte and the termination check: target Protection vs caller Protection](assets/root-7/02-protection.png)

**Tools.** `_PS_PROTECTION` on Vergilius (and `dt nt!_PS_PROTECTION`) is one byte: a `Level` union with `Type:3`, `Audit:1`, `Signer:4`; the `_EPROCESS` page lists `_PS_PROTECTION Protection; //0x87a`. WinDbg's `dt nt!_EPROCESS` shows the same field, and the termination path compares it between caller and target; no privilege lookup is involved.

![online check: Vergilius Project _PS_PROTECTION page, Type:3 Audit:1 Signer:4](assets/root-7/03-tools.png)

## Flag

```
0xV01D{Protection}
```

The field name, capital P.
