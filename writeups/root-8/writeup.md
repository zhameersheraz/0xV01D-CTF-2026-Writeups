# Root - 8

**Category:** Malware Analysis · **Difficulty:** Easy · **Points:** 383 · **Author:** K45W4Ra · 79 solves

The handle attribute handed to `ObOpenObjectByPointer` is `OBJ_KERNEL_HANDLE` (`0x200`): the handle lives in the handle table but user mode cannot reference it.

## Challenge

> What handle-attribute value (handle name) is passed to ObOpenObjectByPointer?
>
> Answer: your answer should be inside 0xV01D{...}

Handout: the eight Root challenges share one **Challenge data** link, `https://file.kiwi/42166b22#XM60Z3nRCWoDORPxBusXZA`, the rootkit driver the questions walk through. The file.kiwi room now answers **410 Blocked content** (and the old `filekiwi.io` domain 404s), so the driver could not be re-downloaded while writing this; each answer is checked against the public x64 kernel-structure references (Vergilius Project, Microsoft Learn, the mingw-w64 `winnt.h`) and the WinDbg/IDA commands that give the same numbers on a real machine.

![the Root - 8 challenge dialog](assets/root-8/01-challenge.png)

## Solution

`ObOpenObjectByPointer(Object, HandleAttributes, PassedAccessState, DesiredAccess, ObjectType, AccessMode, Handle)` takes a `ULONG` of `OBJ_*` flags as `HandleAttributes`: `OBJ_INHERIT` `0x2`, `OBJ_PERMANENT` `0x10`, `OBJ_EXCLUSIVE` `0x20`, `OBJ_CASE_INSENSITIVE` `0x40`, `OBJ_OPENIF` `0x80`, `OBJ_OPENLINK` `0x100`, `OBJ_KERNEL_HANDLE` `0x200`, `OBJ_FORCE_ACCESS_CHECK` `0x400`.

The rootkit passes **`OBJ_KERNEL_HANDLE`** (`0x200`). The handle-table entry is then marked as a kernel handle: the driver can use it normally in kernel mode, but any user-mode attempt to reference or duplicate it fails with `STATUS_INVALID_HANDLE`. That keeps the opened process handle out of user-mode reach while the rootkit still holds it.

![OBJ_* handle attributes with OBJ_KERNEL_HANDLE (0x200) highlighted](assets/root-8/02-obj-kernel-handle.png)

**Tools.** The Microsoft Learn page for `ObOpenObjectByPointer` documents the `HandleAttributes` flags and says it outright: `OBJ_KERNEL_HANDLE`: "the handle can only be accessed in kernel mode. This flag must be specified if the caller is not running in the system process context." The constant is `0x200` (`ntdef.h` / `winternl.h`).

![online check: Microsoft Learn ObOpenObjectByPointer page, the OBJ_KERNEL_HANDLE row](assets/root-8/03-tools.png)

## Flag

```
0xV01D{OBJ_KERNEL_HANDLE}
```

Handle attribute name, upper case.
