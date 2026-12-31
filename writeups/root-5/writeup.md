# Root - 5

**Category:** Malware Analysis · **Difficulty:** Easy · **Points:** 374 · **Author:** K45W4Ra · 85 solves

METHOD_BUFFERED gives the handler one system buffer for both directions: `Irp->AssociatedIrp.SystemBuffer`, at `+0x18`, holds the PID going in and receives the handle coming out.

## Challenge

> In the open-process handler, the handle that ZwOpenProcess produces is written to the exact same address that supplied the input PID: input and output share one buffer. At what hex offset from the base of the IRP is this dual-purpose pointer read?
>
> Answer: your answer should be inside 0xV01D{...}

Handout: the eight Root challenges share one **Challenge data** link, `https://file.kiwi/42166b22#XM60Z3nRCWoDORPxBusXZA`, the rootkit driver the questions walk through. The file.kiwi room now answers **410 Blocked content** (and the old `filekiwi.io` domain 404s), so the driver could not be re-downloaded while writing this; each answer is checked against the public x64 kernel-structure references (Vergilius Project, Microsoft Learn, the mingw-w64 `winnt.h`) and the WinDbg/IDA commands that give the same numbers on a real machine.

![the Root - 5 challenge dialog](assets/root-5/01-challenge.png)

## Solution

For `METHOD_BUFFERED` the I/O manager allocates one system buffer per request: it copies the user's input in before dispatching and copies the result back out on completion. The pointer to it lives in the `AssociatedIrp` union, which on x64 `_IRP` is at **`+0x18`** (shared with `MasterIrp` and `IrpCount`, which do not apply to this path).

So the open-process handler does `mov rbx, qword ptr [rcx+18h]`, reads the PID from `[rbx]`, calls `ZwOpenProcess(&handle, …, pid, …)` with that buffer as the output location, and completes the IRP with `Information = sizeof(HANDLE)`. The handle is written over the PID at the same address; the I/O manager then copies those bytes back to the caller's `Irp->UserBuffer`.

Because input and output share the one pointer, the handler never has to touch the user-mode buffer itself.

![AssociatedIrp.SystemBuffer at +0x18, the same address used for the PID in and the handle out](assets/root-5/02-irp-buffer.png)

**Tools.** Vergilius' `_IRP` page (the same numbers as `dt nt!_IRP`) lists `VOID* SystemBuffer; //0x18` inside the `AssociatedIrp` union at `+0x18`. In the handler, IDA shows `mov rbx, [rcx+18h]`, the PID read from `[rbx]`, and the `ZwOpenProcess` call writing its handle back to the same buffer.

![online check: Vergilius Project _IRP page, AssociatedIrp.SystemBuffer at //0x18](assets/root-5/03-tools.png)

## Flag

```
0xV01D{0x18}
```

Hex offset from the base of the IRP.
