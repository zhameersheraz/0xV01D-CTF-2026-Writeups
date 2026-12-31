# Vaultline Authenticator

**Category:** Mobile · **Difficulty:** Hard · **Points:** 107 · **Author:** 0xSpogne · 62 solves

An Android 2FA app whose visible DEX is only a loader. The real app is a packed DEX inside `assets/vl/core.bin`, wrapped with a SHA-256 keystream keyed by the APK signing certificate. It asks for a 16-character enrolment code checked by a small custom VM in `libshell.so`, and it ships a recovery blob importer whose record copy overflows a heap struct into a function pointer. The flag is a 44-byte blob in `libshell.so`, XORed with two keystreams: one from the VM program, one from the solved enrolment code.

## Challenge

> "Vaultline Authenticator" is an enterprise 2FA app. When you unpack it, the real app is nowhere to be found: the visible DEX is only a shim that loads the real payload from `assets/vl/core.bin` into memory.
>
> Inside: anti-analysis protections, a custom-opcode VM guarding the registration code, and a "recovery bundle" importer containing a heap overflow that lets you overwrite a function pointer.
>
> The flag is double-wrapped inside `libshell.so`, and its inner key is the registration code itself, which is not stored in the package and must be solved.

![the Vaultline Authenticator challenge dialog](assets/vaultline-authenticator/01-challenge.png)

The screenshot lists the first artifact the platform served: `com.vaultline.authenticator.apk`, 802,614 bytes, SHA-256 `263d3556fedfcca4984d5ae71fec0dbaffc4b73a10cd7bd2b0ce005e9bd99acd`. Later the same challenge file was updated. The current download is `com.vaultline.authenticator.apk`, 1,113,702 bytes, SHA-256 `60766a0f1ab75fc17d51c89e2ae5045d244030c917ad743918ec07b1b533672b`. Both are signed with the same certificate (cert SHA-256 `e77815c03acaaa4de2bbb29f2c58f63f148d298216a0f4df1b841d22aa72f084`), carry the same VM program and the same registration code, and unpack to almost the same `core.dex` (only `CoreEntry.init` gained a null check). The old build has no payload helper and no 44-byte blob, so the flag cannot be issued there. Everything below is the updated build.

![the chain from the shim to the flag](assets/vaultline-authenticator/02-flow.png)

## Solution

### 1. The shim and `core.bin`

`classes.dex` is a shim merged with AndroidX. Its `Shell.a(Context)` reads `assets/vl/core.bin`, calls `LL5.u(Context)` for the key material, then calls the native `Shell.unwrapBundle(core, material)` and loads the result with `InMemoryDexClassLoader`.

`LL5.u` hashes the APK signing certificate with SHA-256. The certificate sits in the APK Signing Block under the v2 id `0x7109871a` (873-byte DER). `unwrapBundle` derives `d0 = SHA-256(material || "vaultline-core-v5")` and XORs the blob with `SHA-256(d0 || 0x00) || SHA-256(d0 || 0x01) || ...`, 32 bytes at a time, counter as one byte. That is the same "seal" helper the author used in Harbor Reader.

Unwrapping `core.bin` (17,276 bytes) gives `core.dex`, a valid `dex\n035` file of 17,276 bytes whose header SHA-1 matches its contents:

```
cert        873 bytes
material    SHA-256(cert) = e77815c03acaaa4de2bbb29f2c58f63f148d298216a0f4df1b841d22aa72f084
core.bin    17276 bytes
plaintext   b'dex\n035\x00', 17276 bytes
dex sha-1   9c4134cb6ddb64d8dbd3669dae5de11db5a1ee9f
header sha-1 9c4134cb6ddb64d8dbd3669dae5de11db5a1ee9f
```

The script is `unwrap.py` in `.workbuddy-ai/work/vaultline/solve/`. Note that the 2,860 random bytes under signing block id `0x504b4453` are the same in both builds and are never read by anything. They look like a payload but are padding.

### 2. The policy VM and the registration code

`core.dex` has the expected pieces: `EnrolActivity` takes the 16-character enrolment code, uppercases it, checks its length and calls `NativeBridge.checkEnrolment`, which reflectively invokes `Shell.vmCheck(String)` in `libshell.so`. `RecoveryActivity` hex-decodes a blob and calls `Shell.importBlob(byte[])`.

`libshell.so` (x86_64 15,304 bytes, arm64 15,480 bytes) runs anti-debug checks on load (`ptrace`, `TracerPid`, `frida`, `xposed`, `/proc/self/maps`) and then `vmCheck` calls the policy VM interpreter with the UTF-8 code string. The program is 871 bytes at `0xe90` in the x86_64 build and at `0xde1` in the arm64 build, byte-identical in both.

The VM has 8 registers, a 0x1001 step budget and 15 opcodes (`LI`, `LIS`, `LDB`, `MOV`, add/sub/xor/mul, `SHL`, `JMP`, three conditional branches, accept and reject). For each of the 16 characters it first rejects anything outside `'2'..'Z'` and rejects `I` and `O`, then mixes the character into one of four 32-bit accumulators:

```
r[i mod 4] = (r[i mod 4] ^ c) * K[i]  (mod 2^32)
init  r0 = 0x1505  r1 = 0x9dc5  r2 = 0x2545  r3 = 0x7f4a
K     [0x1000193, 0x21, 0x8088405d, 0x10dcd, 0x6c078965, 0x95, 0x41c64e6d, 0x19660,
       0x2545f491, 0xfd, 0x9e3779b1, 0x27101, 0x85ebca6b, 0x1a5, 0xc2b2ae35, 0x3091d]
final r0 == 0x1968d2a0  r1 == 0xa0e4207e  r2 == 0x99a0ee43  r3 == 0x6030ddf4
```

Because `i mod 4` is the only coupling, each accumulator sees exactly four characters: positions 0,4,8,12 for `r0`, 1,5,9,13 for `r1`, and so on. The alphabet has 39 characters, so each accumulator is a 39^4 = 2.3M search, about 25 seconds in plain Python. Each one has a single hit: `VQZB`, `L3X4`, `7M2N`, `K9TP`. Interleaving them by position gives the enrolment code:

```
code VL7KQ3M9ZX2TB4NP  VM verdict 1  regs 1968d2a0 a0e4207e 99a0ee43 6030ddf4
```

![the policy VM and the accumulator split](assets/vaultline-authenticator/03-vm.png)

On accept, `vmCheck` copies the code into a 65-byte buffer in bss (`0x244d0`) and sets the enrolled flag at `0x244c0` to 1. `solve_vm.py` solves and re-runs the real bytecode on the result.

### 3. The importer and the helper with no callers

`importBlob` reads a VLRB header (`magic 0x42524c56`, u16 version 5, u16 kind, u32 record length), allocates a 0xf0-byte struct with `calloc`, copies the header, and sets the function pointer at `+0x48` to a report logger (`0x2820` in x86_64, `0x2720` in arm64).

Two kinds exist. Kind 2 does not need enrolment and logs `handler=%p guard=%d enrolled=%d protocol=%s`, so it prints the logger pointer and leaks the `libshell.so` base (handler minus `0x2820`). Kind 1 needs the enrolled flag, copies `record length` bytes from the blob into `+0x08` of the struct, and then calls the function pointer with `rdi` set to that record buffer. The only bound on the copy is against the blob size, so a record of 0x48 bytes or more runs past the 64-byte record field and overwrites the handler pointer at record offset `0x40`.

The updated build adds a function at `0x24b0` in x86_64 (`0x2434` in arm64) that nothing in the file calls or references, not even as data. It checks the enrolled flag and the stored code, then copies a 44-byte blob from `.rodata` (`0x1200` in x86_64, `0x1148` in arm64), XORs it with two SHA-256 keystreams, and logs `recovery payload issued: %s` through `__android_log_print`. If enrolment is missing it logs `no accepted enrolment code; payload stays sealed` instead. That is the function pointer the overflow is meant to reach: send a kind 2 blob to learn the base, enrol with the solved code, then send a kind 1 blob whose record is at least 0x48 bytes with `base + 0x24b0` little-endian at record offset `0x40`.

![the importer struct, the overflow and the helper](assets/vaultline-authenticator/04-importer.png)

### 4. The seal

The helper derives two keys and XORs the 44-byte blob with both streams:

```
key1 = SHA-256(policy program, 871 bytes)   = 0b4980dc8c8138620808efb44b894ba23349fa446724d3465de4172ca50eb59f
key2 = SHA-256("VL7KQ3M9ZX2TB4NP")           = c30c4379a0c2e36bf6f6dc439f368506d3f9b4ed9b4ee9e7d84e1f8d4e84177c
stream(key) = SHA-256(key || 0x00) || SHA-256(key || 0x01) || ...
flag = blob[0x1200:0x122c] XOR stream(key1) XOR stream(key2)
```

That is the "double wrap": the outer stream comes from the VM program in `libshell.so`, the inner stream from the enrolment code. `derive_flag.py` takes the program and the blob straight out of either build; the blob bytes are `66237bd7c970072eed9a18acf9f65fd9d3d34850a5e15a6f4b56925116877d7d9eaf1a1d5b8891388531962c`, and both the x86_64 blob at `0x1200` and the arm64 blob at `0x1148` decrypt to the same string.

![the two keystreams around the 44-byte blob](assets/vaultline-authenticator/05-seal.png)

![derive_flag.py with each block labelled](assets/vaultline-authenticator/06-script.png)

To make sure the arithmetic matches the real code, `emu_helper.py` loads the x86_64 `libshell.so` in unicorn, sets the enrolled flag and the code buffer by hand, stubs `strnlen`, `memcpy` and `__android_log_print`, and calls the helper at `0x24b0` with a fake record pointer. With enrolment off it logs the sealed message; with enrolment on it logs the flag and `record context: %.16s`. The same run also shows the two output lines from the script on both builds.

![script output and the unicorn run of the real helper](assets/vaultline-authenticator/07-run.png)

## Flag

```
0xVO1D{unp4ck_th3_vm_th3n_sm4sh_th3_h4ndl3r}
```

The prefix is `0xVO1D` with a letter `O`, not a zero. That is what the helper prints, byte for byte (same spelling as Harbor Reader).
