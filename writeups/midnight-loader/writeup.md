# Midnight Loader

**Category:** Malware Analysis · **Difficulty:** Easy · **Points:** 232 · **Author:** Simple0x · 43 solves

A 46 KB MinGW x64 console sample with seven anti-debug probes, a pile of decoy flags and one 32-byte string in `.rdata` that `main` compares against the input. The probes and decoy hashes write to globals nobody reads; the real string is `STATIC_SESSION_FLAG`.

## Challenge

> I love Midnight
>
> Challenge Files: https://gofile.io/d/VKQLRc5e

![The Midnight Loader challenge dialog](assets/midnight-loader/01-challenge.png)

Handout: `MidnightLoader.exe` (46,980 bytes, SHA-256 `3560b4730cc323853e2430a4dd180d6df0dc3cbd7ea77d8055a37e5b07c7741b`). The gofile link is just the sample.

## Solution

### The binary

PE32+ x64 console, MinGW-w64 GCC 16.2.0, 46,980 bytes. The COFF symbol table is intact, so the function names are readable: `main` at `0x140002400`, plus `probe_peb`, `probe_imports`, `probe_registers`, `probe_vm`, `probe_native`, `probe_windows`, `watch_window`, `probe_timing`, `decoy_gate_probe` and `runtime_integrity_placebo`.

Imports are KERNEL32 (the anti-debug set: `IsDebuggerPresent`, `CheckRemoteDebuggerPresent`, `GetThreadContext`, `QueryPerformanceCounter`, `VirtualProtect`, and friends), USER32 (`EnumWindows`, `GetWindowTextW`, `IsWindowVisible`) and the CRT (`fgets`, `puts`, `strcmp`, `strlen`). The banner says `MIDNIGHT LOADER v2.4` and `offline sample / no network calls`; there is no socket import.

### The check

`main` first calls `runtime_integrity_placebo`. That runs seven probes: PEB `BeingDebugged`/`NtGlobalFlag`, imported debug APIs, debug registers through `GetThreadContext`, the CPUID hypervisor bit plus a module check against `sbiedll.dll`, `vboxhook.dll`, `vmcheck.dll` and `cmdvrt64.dll`, `NtQueryInformationProcess` (ProcessDebugPort, ProcessDebugObjectHandle, ProcessDebugFlags), an `EnumWindows` title watch list (x64dbg, WinDbg, IDA Pro, Ghidra, Cheat Engine, Process Hacker, Frida, ...) and an RDTSC/QPC timing check. The probe results are folded into `g_placebo_sink` at `0x140008014`, which nothing reads.

Then `main` copies the 32-byte string at `0x140004680` (symbol `STATIC_SESSION_FLAG`) into `[rsp+0x20]`:

```
0xV01D{dropper_statickey_loader}
```

It also builds a 74-byte config blob from that string with a byte transform (table at `0x140004670`) and prints its base64. The blob starts with `MLDR` and is only a transform of the real flag, not another flag. The rest of the output is bait: the `fake_flags` array at `0x140004920` holds 12 `0xV01D{Dropper_...}` strings, the telemetry base64 decodes to `session_flag=0xV01D{Dropper_Qx7mN4pR_Payload}`, and the stage2 base64 says `This is not shellcode. Not the session flag.`

The prompt loop asks `recovered session flag (%d/3) > `, reads a line with `fgets`, strips trailing whitespace, calls `decoy_gate_probe` (which hashes the input into `g_decoy_sink` at `0x140008010`, also never read), then checks `strlen(input) == 32` and compares the bytes with the stack copy. On a match it prints `[+] config verified. Dead drop unlocked.` and `session flag: 0xV01D{dropper_statickey_loader}`.

![main: copy STATIC_SESSION_FLAG, prompt, length check, SSE compare, print](assets/midnight-loader/02-check.png)

![the real string vs the fake flags, base64 caches, config blob and probes](assets/midnight-loader/03-decoys.png)

### The string

A short solver maps `0x140004680` to a file offset through the PE sections and prints the 32 bytes.

![rendered transcript: solve.py prints the static session flag](assets/midnight-loader/04-run.png)

```python
PATH = sys.argv[1] if len(sys.argv) > 1 else "MidnightLoader.exe"
VA = 0x140004680
SIZE = 32

pe = pefile.PE(PATH)
data = open(PATH, "rb").read()
rva = VA - pe.OPTIONAL_HEADER.ImageBase
for s in pe.sections:
    if s.VirtualAddress <= rva < s.VirtualAddress + s.SizeOfRawData:
        off = s.PointerToRawData + rva - s.VirtualAddress
        print("STATIC_SESSION_FLAG @ 0x%x" % VA)
        print(data[off:off + SIZE].decode())
        break
```

![solve.py: map the VA to a file offset and print 32 bytes](assets/midnight-loader/05-script.png)

## Flag

```
0xV01D{dropper_statickey_loader}
```
