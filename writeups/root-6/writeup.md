# Root - 6

**Category:** Malware Analysis · **Difficulty:** Easy · **Points:** 368 · **Author:** K45W4Ra · 89 solves

`EPROCESS.Token` is an `EX_FAST_REF`: a union whose low bits on x64 (four of them) hold a pre-acquired reference count, with the object pointer in the upper bits.

## Challenge

> On x64 Windows, EPROCESS.Token is not a plain pointer: it is a union type whose low bits cache pre-acquired object references. Name this type.
>
> Answer: your answer should be inside 0xV01D{...}

Handout: the eight Root challenges share one **Challenge data** link, `https://file.kiwi/42166b22#XM60Z3nRCWoDORPxBusXZA`, the rootkit driver the questions walk through. The file.kiwi room now answers **410 Blocked content** (and the old `filekiwi.io` domain 404s), so the driver could not be re-downloaded while writing this; each answer is checked against the public x64 kernel-structure references (Vergilius Project, Microsoft Learn, the mingw-w64 `winnt.h`) and the WinDbg/IDA commands that give the same numbers on a real machine.

![the Root - 6 challenge dialog](assets/root-6/01-challenge.png)

## Solution

`EPROCESS.Token` is declared as `EX_FAST_REF`, a one-word union:

```c
typedef struct _EX_FAST_REF {
  union {
    PVOID     Object;
    ULONG_PTR RefCnt : 4;   // x64; 3 bits on x86
    ULONG_PTR Value;
  };
} EX_FAST_REF;
```

The low bits are not tag bits to throw away: the kernel stores a fast-reference count there (a pre-acquired reference taken while the object header lock was already held), so the common case can hand out a reference without touching the object. Reading the pointer means masking them off (`Value & ~0xFull` on x64), which is exactly what the `Object` view does.

The type name is the answer: **`EX_FAST_REF`**.

![EX_FAST_REF: the 60-bit object pointer and the 4-bit RefCnt on x64](assets/root-6/02-ex-fast-ref.png)

**Tools.** Vergilius' `_EX_FAST_REF` page (and `dt nt!_EX_FAST_REF`) shows the union: `VOID* Object; ULONGLONG RefCnt:4; ULONGLONG Value;`. The same site's `_EPROCESS` page lists `_EX_FAST_REF Token; //0x4b8`, so the token is read through that union, never as a bare pointer.

![online check: Vergilius Project _EX_FAST_REF page, RefCnt:4 in the union](assets/root-6/03-tools.png)

## Flag

```
0xV01D{EX_FAST_REF}
```

Type name, upper case, as defined in the kernel headers.
