# Root - 2

**Category:** Malware Analysis · **Difficulty:** Easy · **Points:** 359 · **Author:** K45W4Ra · 95 solves

One register holds `4` from the top of the dispatcher to the token-theft handler: it is the IOCTL stride, the case selector twice over, and the PID of the System process.

## Challenge

> One register, loaded once near the top of the dispatch routine, ends up serving three distinct purposes: it is subtracted from the IOCTL delta to reach the second case, compared against the remaining delta to reach the fourth case, and, still holding the very same value, passed as the PID to PsLookupProcessByProcessId inside the token-theft handler. What is this value (hex)?
>
> Answer: your answer should be inside 0xV01D{...}

Handout: the eight Root challenges share one **Challenge data** link, `https://file.kiwi/42166b22#XM60Z3nRCWoDORPxBusXZA`, the rootkit driver the questions walk through. The file.kiwi room now answers **410 Blocked content** (and the old `filekiwi.io` domain 404s), so the driver could not be re-downloaded while writing this; each answer is checked against the public x64 kernel-structure references (Vergilius Project, Microsoft Learn, the mingw-w64 `winnt.h`) and the WinDbg/IDA commands that give the same numbers on a real machine.

![the Root - 2 challenge dialog](assets/root-2/01-challenge.png)

## Solution

The `IRP_MJ_DEVICE_CONTROL` path computes a delta from the request's `IoControlCode` and the driver's base code, then walks a switch. IOCTL codes in one driver are laid out four apart (the low two bits of the code carry the transfer type and required access, and both `METHOD_BUFFERED` and `FILE_ANY_ACCESS` are zero), so the deltas step `0, 4, 8, 0xC, …`.

The register is loaded once near the top with **`4`** and reused: `sub delta, R` reaching zero is the second case (`delta == 4`), `cmp delta', R` being equal is the fourth case (the remaining delta after subtracting `R` is `4`, i.e. `delta == 8`), and the same value is then moved into `ecx` and handed to `PsLookupProcessByProcessId`.

Passing `4` as a PID is not an accident: PID 4 is the **System** process (`ntoskrnl.exe`). The token-theft handler looks it up, references its primary token and writes it into the caller's `EPROCESS.Token`: the classic SYSTEM-token steal, with `4` doubling as the IOCTL step.

![the dispatcher: R = 4 subtracted from the IOCTL delta, compared again, then passed as the PID](assets/root-2/02-dispatch.png)

**Tools.** The WDK docs for `CTL_CODE` show why the step is four: the function number is shifted left by two (`(Function) << 2`), so consecutive function codes in one driver differ by `4`. In IDA/Ghidra the dispatcher loads that `4` into one register once and reuses it for the `sub`/`cmp` pair and then for `mov ecx, 4` before `call PsLookupProcessByProcessId`; PID 4 is the System process.

![online check: Microsoft Learn CTL_CODE macro, the Function field is shifted left by 2](assets/root-2/03-tools.png)

## Flag

```
0xV01D{0x4}
```

Hex, with the `0x` prefix, as the dialog asks.
