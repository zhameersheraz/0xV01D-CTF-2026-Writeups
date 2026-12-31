# Vault Gate

**Category:** Forensics · **Difficulty:** Medium · **Points:** 266 · **Author:** GHOST

A 6.1 MB 32-bit checker asks for a PIN, and the whole program runs on signals: one fixed straight-line block per pass, imports fired through SIGSEGV traps. Emulating it locally and using the pass count as an oracle gives the eight-character PIN `93588491`; the remote gate returns the flag.

## Challenge

> Find the PIN. Open the gate.
>
> Flag format: 0xV01D{...}

![The Vault Gate challenge dialog](assets/vault-gate/01-challenge.png)

Handout: `Vault Gate` (6,121,100 bytes, SHA-256 `d73c0203037ab15024a24425fe263ed9b81046fe4d0501eab3380b547df890a1`). The page also starts a remote gate reached with `nc`: it prints `== vault remote gate ==`, asks `PIN:`, and answers `REJECTED` to a wrong one.

## Solution

### The checker runs on signals

`checker` is a 32-bit x86 ELF whose only imports are `open`, `read`, `write`, `close`, `sbrk`, `getpid`, `gettimeofday`, `clock`, `sigaction` and `exit`. Entry `0x80490bc` installs two handlers (`SIGSEGV` at `0x80490b0`, `SIGILL` at `0x8049137`) and then never leaves one fixed block: each pass runs `0x8049137 -> 0x8073811` straight-line (31,403 instructions, no branches), ends with `mov cs, eax` (`8e c8`) at `0x8073811`, the kernel raises SIGILL and re-enters at `0x8049137`. A failing run is 2891 passes, a successful one 4571.

Libc calls use a second trick. The code stores the PLT target in `0x861e264`, puts the arguments on the VM stack at `0x861e1xx`, then dereferences a null pointer. The SIGSEGV handler runs `mov esp, [0x841e1c0]; jmp [0x861e264]`, and the call returns to the instruction after the fault. Every import in the log comes from one of these traps: `open` at `0x80577b6`, `read` at `0x806cc58`, `write` at `0x8072f74`, `exit` at `0x8049638`.

![the signal-driven checker: one pass per SIGILL, imports via a SIGSEGV trap](assets/vault-gate/02-vm.png)

Most of the 5.9 MB `.data` is arithmetic camouflage: `0x8088fc0` is 131,072 pointers into `0x8108fc4`, which holds the identity `0..0x1ffff`; `0x8078690` points at 256 rows of a 257-byte identity matrix; `0x821dc00` is a 256-entry identity. The interesting bytes sit at the start. `0x8075030` holds the 32-byte constant `e05440cd452f85ca4b6d6e26321c28bdf4fcb6c8eb0e49db43fed8a4093c664d`, eight little-endian dwords. `0x8075050` holds 13 bytes that XOR `0x5a` into `/dev/urandom`.

The handout is a Linux ELF and this box is Windows, so the checker runs under a small unicorn harness: map the ELF, stub the ten imports, send `UC_ERR_INSN_INVALID` to `0x8049137` and unmapped accesses to `0x80490b0`.

### What the program does

The pass numbers tell the story (fallback run, `open("/dev/urandom")` fails):

- 22: `open("/dev/urandom")`. When the open succeeds the checker reads 8 random bytes and closes the fd; those bytes change the pass count (2891 becomes 2446 on a failing input) but not the accept/reject decision. When it fails, an 8-byte fallback seed from `getpid`, `gettimeofday` and `clock` is built at `0x861e390`.
- 2556: `write(1, "vault-gate> PIN: ", 17)` then `read(0, buf, 40)` into `0x861e1b0`, then the first byte is scanned at `0x806d8f7`.
- 2557..2564: the remaining bytes are scanned one per pass; `\n` (10) and `\r` (13) end the scan. The index is at `0x861e1ac`, the byte count at `0x861e188`.
- 2564: if the newline sits at index 8 (an 8-character PIN), `0x861e184` is set to 1 and the check starts. Every other length falls through to the fail path: total passes are `332 + L` for an `L`-character PIN, while `L = 8` gives 343, the three extra passes being the check entry.
- 2567: the first compare reads blob dword 0 at `0x80539cf` and `buf[0]` at `0x806ec45`. A mismatch sets `0x861e184 = 0` and leaves. A match runs 98 to 328 more passes in this run (the gap varies with the seed-driven loop), then compares `buf[1]` with blob dword 1. The compare passes for the eight positions are 2567, 2700, 2966, 3177, 3284, 3467, 3565 and 3893.
- After the eighth match the checker prints `vault-gate> seal released. relay this PIN to the remote gate.`; any mismatch prints `vault-gate> seal holds.`. Both end with `exit(1)`.

![the check: length 8, then one dword per character, early exit](assets/vault-gate/03-check.png)

### The oracle

The early exit makes the pass count an oracle, but a full run per candidate is slow. The faster way is to snapshot the emulator right before a compare pass, restore it for each of the 256 byte values, run exactly one pass, and keep the value that leaves `0x861e184` at 1. The compare pass is found automatically: a read hook on `0x8075030..0x807504f` fires when the pass reads blob dword `i`.

![the oracle: snapshot, try 0..255, keep flag == 1](assets/vault-gate/04-oracle.png)

| pos | compare pass | blob dword | byte | prefix |
| --- | --- | --- | --- | --- |
| 0 | 2567 | `0xcd4054e0` | `9` | `9` |
| 1 | 2700 | `0xca852f45` | `3` | `93` |
| 2 | 2966 | `0x266e6d4b` | `5` | `935` |
| 3 | 3177 | `0xbd281c32` | `8` | `9358` |
| 4 | 3284 | `0xc8b6fcf4` | `8` | `93588` |
| 5 | 3467 | `0xdb490eeb` | `4` | `935884` |
| 6 | 3565 | `0xa4d8fe43` | `9` | `9358849` |
| 7 | 3893 | `0x4d663c09` | `1` | `93588491` |

### Verify and submit

`solve_final.py` runs the whole thing from the handout: emulate to pass 2564, recover the eight bytes, then replay the finished PIN and print the checker's line.

![rendered transcript: solve_final.py recovers 93588491 and the local checker prints seal released](assets/vault-gate/05-local.png)

The PIN also passes when `/dev/urandom` succeeds (that path reaches `seal released` at pass 4164 instead of 4571). The remote gate was first probed with `test`, which printed `REJECTED`, then given the recovered PIN:

![rendered transcript: remote gate REJECTED for test, flag for 93588491](assets/vault-gate/06-remote.png)

### The script

The oracle loop from `solve_final.py`; the rest of the file is the unicorn ELF loader, the PLT stubs and the signal handling.

```python
prefix = b""
for i in range(8):
    target = BLOB + 4 * i
    restore(ctx0, mem0, stk0)
    set_input(prefix)
    blob_read[0] = None
    k = 0
    while blob_read[0] != target:
        k += 1
        blob_read[0] = None
        run_pass()
        if k > 5000:
            raise SystemExit("compare pass not found at position %d" % i)
    restore(ctx0, mem0, stk0)
    set_input(prefix)
    run_passes(k - 1)
    ctx_i = mu.context_save()
    mem_i = bytes(mu.mem_read(MEM_LO, MEM_HI - MEM_LO))
    stk_i = bytes(mu.mem_read(STACK_BASE, STACK_SIZE))
    hits = []
    for c in range(256):
        restore(ctx_i, mem_i, stk_i)
        mu.mem_write(INBUF + i, bytes([c]))
        run_pass()
        if read_flag() == 1:
            hits.append(c)
    if len(hits) != 1:
        raise SystemExit("position %d: %d candidates" % (i, len(hits)))
    prefix += bytes([hits[0]])
    print("position %d: compare at pass %d, byte %r (0x%02x), prefix %s" % (i, 2564 + k, chr(hits[0]), hits[0], prefix.decode()))

print("PIN:", prefix.decode())
```

![solve_final.py: the oracle loop, annotated](assets/vault-gate/07-script.png)

## Flag

```
0xV01D{white_dome_tints_firm_pivot_turns_shallows}
```
