# Marionette

**Category:** Malware Analysis · **Difficulty:** Hard · **Points:** 100 · **Author:** 0xCicada

A 23 KB stripped x64 implant: an `MRI1` hello with agent id `M-0001A7`, an 8-byte handler nonce, a 16-byte RC4 challenge-response inside a 19-byte frame, then an RC4-encrypted tasking reply. The 16-byte secret is two `movabs` immediates in `main`.

## Challenge

> We caught an implant beaconing out of a compromised box. We pulled the binary; its handler (C2) is still up. Figure out how the agent talks to its handler, speak the protocol yourself, and get the handler to hand over what it's holding.
>
> You get Marionette.exe (reverse it: Ghidra / x64dbg). Press Start Instance to get your own live handler (nc HOST PORT). The agent is a stripped native Windows binary: it uses one crypto primitive and a simple framed protocol, and everything you need to authenticate is inside it. Recover the key, reproduce the handshake, and read the handler's reply.
>
> Flag Format: 0xV01D{...}

![The Marionette challenge dialog](assets/marionette/01-challenge.png)

Handout: `Marionette.zip` (8,295 bytes, SHA-256 `ef0cee650446bd0d12d0b04ffd7cba32de2aae580d2208295adcafbb967be0fa`) with one file, `Marionette.exe` (23,552 bytes, SHA-256 `024aef0c484c01a40f5e2a5ca5d38d832309761c17014e4867e6c5b4fd3b18af`). Defender flags the zip on Windows, so the sample was unpacked on the Linux side. Live handler: `5.63.19.105:31100`.

## Solution

### The binary

`Marionette.exe` is a PE32+ x64 console binary built with MinGW-w64 14.2.0 and stripped. `.pdata` gives 61 functions. It imports only the CRT and `WS2_32` (`WSAStartup`, `socket`, `connect`, `send`, `recv`, `closesocket`, `htons`, `inet_pton`), plus `libgcc_s_dw2-1.dll` for unwinding. No crypto library.

The strings give it away: `203.0.113.47` (TEST-NET-3, the built-in handler at port 9000), `M-0001A7`, `[marionette] no route to handler`, `[marionette] bad handler`, `[marionette] handler refused (0x%02x)` and `[marionette] tasking: %.*s`.

`main` is at `0x140003540` (932 bytes). Three helpers do the work:

- `0x140001700`: RC4 KSA. Fills `S[i] = i`, then `j += S[i] + key[i % keylen]`, swaps `S[i]`/`S[j]`; stores `i = j = 0` at `state+0x100`.
- `0x1400018c0`: RC4 PRGA and XOR over a buffer, continuing from `i`/`j` at `state+0x100` and `state+0x104`.
- `0x140001860`: `recv_exact` loop.

### The handshake

The binary connects, sends 12 bytes (`MRI1` + `M-0001A7`), reads 12 bytes, checks the `MRI1` tag and keeps the last 8 bytes as the nonce. Then it builds three RC4 states from one 16-byte secret, the nonce and two direction bytes.

![four messages: hello, challenge, auth frame, reply](assets/marionette/02-protocol.png)

`main` loads the secret as two immediates: `r14 = 0x8df79f39eb874891` and `r15 = 0x77257f56113ef67a`, stored little-endian, so `secret = 914887eb399ff78d7af63e11567f2577`. Key A is `secret || 01`, key B is `secret || 02`, key C is `secret || nonce`.

![secret from two movabs, three RC4 states, frame and reply layout](assets/marionette/03-keys.png)

The client takes 16 bytes of RC4 keystream from state C, puts them after `00 11 01` (length 17, type 1), RC4-encrypts the 19-byte frame with state A and sends it. The reply is read as 2 bytes (RC4 with state B, big-endian length) followed by that many bytes from the same state B stream. Byte 0 is the status; `0x10` means tasking and the rest is the message.

The Python RC4 matches the binary byte for byte: the KSA and PRGA functions were emulated from the PE with unicorn for a test nonce and compared against a plain implementation.

![main: hello, three KSA calls, the 19-byte frame, state B reply](assets/marionette/04-main.png)

### One connection

`client.py` was tested against a local mock handler first, then run once against the instance. It sends the hello and one auth frame, reads one reply and closes.

![rendered transcript: one handshake, the reply decrypts to the flag](assets/marionette/05-run.png)

The handler returned nonce `9d0ae89c49c67bbc`. The frame was `001101` + `1c6d00d9e02e99f361024c1a7ba3e7b7` before encryption and `3eb1f15337bbbb1aaf14642bd8f815d3b41b74` on the wire. The reply was 35 bytes: status `0x10` and the 34-byte string `0xV01D{0hjbgd1b1eqaexemsp1ph7nou4}`.

### The script

The part of `client.py` that builds the proof, the frame and the reply read:

```python
SECRET = bytes.fromhex("914887eb399ff78d7af63e11567f2577")

st_c = rc4_init(SECRET + nonce)
proof, st_c = rc4_crypt(st_c, b"\x00" * 16)

st_a = rc4_init(SECRET + b"\x01")
enc, st_a = rc4_crypt(st_a, b"\x00\x11\x01" + proof)
sock.sendall(enc)

st_b = rc4_init(SECRET + b"\x02")
raw_len, st_b = rc4_crypt(st_b, recv_exact(sock, 2))
length = struct.unpack(">H", raw_len)[0]
body, st_b = rc4_crypt(st_b, recv_exact(sock, length))
```

![client.py: the RC4 helpers and the single handshake, annotated](assets/marionette/06-script.png)

## Flag

```
0xV01D{0hjbgd1b1eqaexemsp1ph7nou4}
```
