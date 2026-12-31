# Short Changed

**Category:** Crypto · **Difficulty:** Hard · **Points:** 100 · **Author:** 0xCicada

A P-256 ECDSA mint that signs any authorization except the crown-jewel one. The nonces come from `secrets.randbits(240)`, so the top 16 bits of every `k` are zero. 140 signatures on one connection turn that into a Hidden Number Problem; LLL recovers the private key in 9 seconds, and the forged signature opens the vault.

## Challenge

> The Royal Mint of 0xV01D authorizes every coining with the Mint Master's ECDSA signature. He will sign any authorization you bring him, except the one that mints the crown jewel. The vault opens only for a valid signature of that forbidden authorization, and he will never sign that one for you.
>
> Your task: forge his seal.
>
> White-box: the full service source is in the handout (server.py, ec.py). The curve and the signatures are textbook; the flaw is in how the server picks its nonce. No brute-force required.
>
> Press Start Instance to get your own nc command.
>
> Flag Format: 0xV01D{...}

![the Short Changed challenge dialog](assets/short-changed/01-challenge.png)

Handout: `Short Changed.zip` (2,912 bytes, SHA-256 `406e675f8295e326dd7e6a1c89b6caceca242b1ae70586a44b5bdbaf8bd15064`) with two files: `server.py` (5,210 bytes, 134 lines) and `ec.py` (1,537 bytes, 59 lines, textbook P-256).

![server.py: the whole bug is one constant](assets/short-changed/02-source.png)

- `D` is random per process and `Q = D*G` is printed in the banner.
- `NONCE_BITS = 240` and `k = secrets.randbits(NONCE_BITS) or 1`, so `0 < k < 2^240`.
- `PRIV = b"MINT crown-jewel-of-the-void -> bearer"`. Option 1 refuses it (and anything containing `crown`), option 2 accepts any `(r, s)` that passes `ec.verify(hti(PRIV), r, s, Q)`.

## Solution

### 16 bits of nonce per signature

From `s = k^-1 (z + r d) mod n`:

```
k = s^-1 z + s^-1 r d  (mod n)  =  t d + u  (mod n)
```

with `t = r s^-1`, `u = z s^-1`, and `0 < k < 2^240` while `n ≈ 2^256`. The top 16 bits of every nonce are zero, so each signature leaks 16 bits of `d`.

![16 bits of nonce per signature](assets/short-changed/03-lattice.png)

### The lattice

With `m = 140` signatures (`mint 0` to `mint 139`, none containing `crown`), `B = 2^240`, the lattice is spanned by

```
row i    (i = 1..m) :  n^2 in column i, 0 elsewhere
row m               :  ( t_1 n, ..., t_m n, B, 0 )
row m + 1           :  ( u_1 n, ..., u_m n, 0, B n )
```

and contains

```
v = d*row_m + row_(m+1) - sum q_i row_i = ( k_1 n, ..., k_m n, d B, B n )
```

where `q_i = (t_i d + u_i - k_i) / n`. At dimension 142 the determinant root is about `2^510.0` and the Gaussian heuristic about `2^511.5`, while `v` is about `2^498.8`, a gap of roughly 12.7 bits. LLL's practical factor at that dimension is about `2^4.4`, so `v` comes out as the first row and `d = v[-2] / B mod n`.

### Collecting and forging

The instance is a `ThreadingTCPServer`, so `D` and `Q` are fixed for the process lifetime. The script keeps one connection open anyway: it sends `1` plus the hex message 140 times, saves the signatures, runs LLL, then sends `2` with the forged `(r, s)` on the same socket.

![setup on Kali: unzip, grep for NONCE_BITS, install python3-fpylll](assets/short-changed/04-setup.png)

```bash
python3 short_solve.py 5.63.19.105 31109
```

![the solver run: 140 signatures, LLL in 9.0 s, private key, forged signature, flag](assets/short-changed/05-run.png)

The recovered key is `d = f927e24a70246f8b096b1c9007fd0749e0b4bd7596a09d776fca031100ea5198`. The forged signature is a plain `sign(hti(PRIV), d, k)` with a random `k`, and `ec.verify(hti(PRIV), r, s, Q)` returns `True` locally before it is sent.

One line in the run is misleading: `[+] all nonces < 2^240: False` is a bug in that diagnostic, not in the key. The check wrote `s ** -1`, which is a float power in Python, instead of `pow(s, -1, n)`, so it was comparing float garbage. The key is confirmed by three other things: `d*G == Q`, all 140 signatures verifying against `Q`, and the vault accepting the signature. The diagnostic was changed to `pow(s, -1, n)` after the run.

### The mint

```
forged r = 4b13f41843bcf5c408c2e4e022373b64dbf73995d9b18aa8f2abb0e1314ed8b6
forged s = 2073ed5ebaa1ce696c4eca637fca856b9d9d77e2b0d7cb575a70f4fcb2a45d48
```

Option 2 answered `The seal is genuine. The vault grinds open:` and printed the flag.

The script (`solve.py`, 269 lines) is self-contained: P-256 math, socket client, the lattice builder with `fpylll`, and an automatic BKZ-20 fallback if LLL misses. If it ever needs more signatures, `--m 200` recollects and retries.

## Flag

```
0xV01D{yluocls37nuaw377ux1yrbt0lf}
```
