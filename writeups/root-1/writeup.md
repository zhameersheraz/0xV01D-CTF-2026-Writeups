# Root - 1

**Category:** Malware Analysis · **Difficulty:** Easy · **Points:** 350 · **Author:** K45W4Ra · 101 solves

The dispatch routine's stack-location fetch is not a call: `IoGetCurrentIrpStackLocation` is a macro, and on x64 the compiler turns it into one pointer load at `+0xB8`.

## Challenge

> The dispatch routine never calls IoGetCurrentIrpStackLocation; the compiler inlined it into a single raw memory read from the IRP itself. At what hex offset from the base of the IRP does it read the current stack-location pointer?
>
> Answer: your answer should be inside 0xV01D{...}

Handout: the eight Root challenges share one **Challenge data** link, `https://file.kiwi/42166b22#XM60Z3nRCWoDORPxBusXZA`, the rootkit driver the questions walk through. The file.kiwi room now answers **410 Blocked content** (and the old `filekiwi.io` domain 404s), so the driver could not be re-downloaded while writing this; each answer is checked against the public x64 kernel-structure references (Vergilius Project, Microsoft Learn, the mingw-w64 `winnt.h`) and the WinDbg/IDA commands that give the same numbers on a real machine.

![the Root - 1 challenge dialog](assets/root-1/01-challenge.png)

## Solution

`IoGetCurrentIrpStackLocation` is not an exported function; in the WDK it is a macro over the IRP's own tail:

```c
#define IoGetCurrentIrpStackLocation(Irp) ((Irp)->Tail.Overlay.CurrentStackLocation)
```

On x64 `_IRP`, `AssociatedIrp` sits at `+0x18`, `IoStatus` at `+0x20`, the small flags and counters at `+0x30`, `UserIosb`/`UserEvent` at `+0x38`/`+0x40`, and the `Tail` union starts at `+0x60`. The member the macro wants, `Tail.Overlay.CurrentStackLocation`, is at **`+0xB8`**, so the inlined read is a single load: `mov rax, qword ptr [rcx+0B8h]` with `rcx` holding the IRP.

The pointer it returns is the `_IO_STACK_LOCATION` for the current driver: `MajorFunction` / `MinorFunction` first, then the `Parameters` union (`DeviceIoControl.IoControlCode`, `InputBufferLength`, `OutputBufferLength`, `Type3InputBuffer`), `DeviceObject`, `FileObject` and the completion routine. Because the stack location is a field and not a call, there is nothing to hook or breakpoint: the dispatcher just indexes into the IRP.

![x64 _IRP layout: Tail.Overlay.CurrentStackLocation at +0xB8 and the inlined load](assets/root-1/02-irp.png)

**Tools.** The layout can be checked without the binary: the Vergilius Project page for `_IRP` (x64, Windows 10 22H2) lists `Tail.Overlay.CurrentStackLocation` at `//0xb8`, the same line WinDbg prints for `dt nt!_IRP`. With the driver open in IDA or Ghidra, the inlined macro is the single `mov rax, [rcx+0B8h]` at the top of the dispatch routine; there is no call to follow.

![online check: Vergilius Project _IRP page, Tail.Overlay.CurrentStackLocation at //0xb8](assets/root-1/03-tools.png)

## Flag

```
0xV01D{0xB8}
```

The offset is the x64 one; the 32-bit `_IRP` has it at a different place.
