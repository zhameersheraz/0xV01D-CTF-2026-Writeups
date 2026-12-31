# Root - 4

**Category:** Malware Analysis · **Difficulty:** Easy · **Points:** 365 · **Author:** K45W4Ra · 90 solves

A driver whose `/GS` cookie was never initialised kills itself in the INIT stub with `__fastfail(FAST_FAIL_GS_COOKIE_INIT)`: code `6`, in decimal.

## Challenge

> If the kernel loader never initialized the driver's security cookie (it is NULL, or still equals the compile-time default constant), the INIT stub self-terminates via __fastfail (int 29h). What is the fast-fail code, in decimal?
>
> Answer: your answer should be inside 0xV01D{...}

Handout: the eight Root challenges share one **Challenge data** link, `https://file.kiwi/42166b22#XM60Z3nRCWoDORPxBusXZA`, the rootkit driver the questions walk through. The file.kiwi room now answers **410 Blocked content** (and the old `filekiwi.io` domain 404s), so the driver could not be re-downloaded while writing this; each answer is checked against the public x64 kernel-structure references (Vergilius Project, Microsoft Learn, the mingw-w64 `winnt.h`) and the WinDbg/IDA commands that give the same numbers on a real machine.

![the Root - 4 challenge dialog](assets/root-4/01-challenge.png)

## Solution

Drivers built with `/GS` get `__security_cookie` and `__security_cookie_complement` written by the kernel loader when the image is mapped. The CRT's INIT stub checks the pair before anything else: cookie is `0`, cookie still equals the compile-time default (`0x00002B992DDFA232` on x64), or the complement is not `~cookie`, and if so it refuses to run.

The refusal is `__fastfail(FAST_FAIL_GS_COOKIE_INIT)`, which is two instructions: `mov ecx, code` followed by `int 29h`. The kernel's fast-fail path (`KiFastFail`) handles the trap and bugchecks the machine: no return, no handler to hook.

The fast-fail codes are an enum in `winnt.h`: `FAST_FAIL_LEGACY_GS_VIOLATION` is 0, `FAST_FAIL_VTGUARD_CHECK_FAILURE` 1, `FAST_FAIL_STACK_COOKIE_CHECK_FAILURE` 2, `FAST_FAIL_CORRUPT_LIST_ENTRY` 3, `FAST_FAIL_INCORRECT_STACK` 4, `FAST_FAIL_INVALID_ARG` 5, and **`FAST_FAIL_GS_COOKIE_INIT` = 6**.

![the INIT stub check and the fast-fail table: FAST_FAIL_GS_COOKIE_INIT = 6](assets/root-4/02-fastfail.png)

**Tools.** The fast-fail codes are a `winnt.h` enum: the mingw-w64 header mirror on GitHub shows `#define FAST_FAIL_GS_COOKIE_INIT 6` at line 9372 (the MS Learn `__fastfail` page names the same `FAST_FAIL_*` constants). The INIT stub's check is the usual `/GS` one (cookie `0`, the compile-time default `0x00002B992DDFA232`, or a complement that is not `~cookie`), and the refusal is `mov ecx, 6; int 29h`.

![online check: winnt.h on GitHub (mingw-w64), line 9372 FAST_FAIL_GS_COOKIE_INIT 6](assets/root-4/03-tools.png)

## Flag

```
0xV01D{6}
```

Decimal, as the dialog asks: `6`, not `0x6`.
