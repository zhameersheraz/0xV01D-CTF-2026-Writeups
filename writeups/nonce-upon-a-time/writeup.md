# Nonce Upon a Time

**Category:** Crypto · **Points:** 100 · **Author:** 0xCicada

AES-GCM with one fixed nonce for every seal. Two 16-byte decrees recover the GHASH subkey `H` with a square root, a known longer decree gives the keystream, and the forbidden decree gets a tag the Sealer accepts.

## Challenge

> The 0xV01D kingdom seals its royal decrees with the Royal Seal (AES-GCM). Bring the Royal Sealer a decree and he'll stamp it, all but the one decree the crown forbids. The vault opens only for a valid seal of that forbidden decree, and the Sealer will never stamp that one for you. So make him believe a seal is real when it isn't.
>
> White-box: the service source is in the handout.
>
> Press Start Instance to get your own nc command.
>
> Flag Format : 0xV01D{...}

![the Nonce Upon a Time challenge dialog](assets/nonce-upon-a-time/01-challenge.png)

Handout: `Nonce Upon a Time.zip` (2,100 bytes, SHA-256 `085ea4a939bfc28308687bf15d24ba7d24be51bc035eb0688379dd9ad4679bdb`) with one file, `server.py` (5,471 bytes, 147 lines). The banner from the instance:

```
nonce        = 13371337133713371337beef
aad          = ROYAL-SEAL-v1
forbidden    = 4752414e542063726f776e2d6f662d7468652d766f696420544f3a207468652d626561726572
```

`forbidden` is 40 bytes: `GRANT crown-of-the-void TO: the-bearer`.

![server.py: one nonce, every seal](assets/nonce-upon-a-time/02-source.png)

- `KEY` is fresh per process, `NONCE` is the constant 12 bytes above.
- `seal()` and `redeem()` both call `AES.new(KEY, AES.MODE_GCM, nonce=NONCE)` and `update(AAD)` with `AAD = b"ROYAL-SEAL-v1"`.
- Option 1 refuses `PRIV` or anything containing `crown`; option 2 only checks `decrypt_and_verify(ct, tag)` and opens the vault when the plaintext equals `PRIV`.

## Solution

### One nonce, every seal

With a 96-bit nonce, GCM uses `J0 = nonce || 0x00000001` and

```
tag = E_K(J0) XOR GHASH_H(AAD, C, L)
```

Reusing the nonce reuses `J0`, the CTR keystream and the mask `E_K(J0)`. The only secrets in the tag are `H = E_K(0^128)` and `E_K(J0)`.

![one nonce, every seal](assets/nonce-upon-a-time/03-gcm.png)

### Recovering H

For a one-block ciphertext the GHASH is `X1 = A*H`, `X2 = (X1 ^ C)*H`, `X3 = (X2 ^ L)*H`, so

```
tag = E ^ A H^3 ^ C H^2 ^ L H
```

Two 16-byte decrees (`decree-one-00001`, `decree-two-00002`) share AAD and length block, so both cancel:

```
T1 ^ T2 = (C1 ^ C2) * H^2
H = ( (T1 ^ T2) / (C1 ^ C2) ) ^ (2^127)
```

The square root is just `x^(2^127)`: squaring is a bijection in GF(2^128) because `2^128 - 1` is odd. Then `E = T1 ^ GHASH_H(AAD, C1, L)` and seal 2 must produce the same `E`. On the live instance both gave `E = 51eccd8464f0149c235376a5b09bdb2d` with `H = 32c1a16980978aeb98a1aabb82f9cfea`.

One implementation detail cost a retry: in GCM's bit order the field identity is `0x8000...0` (MSB is the coefficient of `x^0`), not the integer `1`. Starting the square-and-multiply accumulator at `1` gives a wrong `H` and the two `E_K(J0)` values disagree.

### Forging the seal

A third decree of 46 known bytes gives the keystream `KS = C3 ^ P3`. Then

```
C* = forbidden ^ KS[:40]
tag* = E ^ GHASH_H(AAD, C*, L*)
```

with `AAD = ROYAL-SEAL-v1` and `L*` built from 13 bytes of AAD and 40 bytes of ciphertext. Option 2 accepts it.

### The run

![the solver run: two seals, H, E, forged ciphertext and tag, flag](assets/nonce-upon-a-time/04-run.png)

```
forged ct  = dd250433b49d310f4829b87482df005e500ed520e2aeda1d7f1d75dbe7d4bec1ceffbed66755
forged tag = 4e07bdf23bd33bbca4b521c92b28e1d9
```

The Sealer answered `The Sealer bows. The vault grinds open:` and printed the flag.

`solve.py` is pure standard library: GF(2^128) multiply/pow/sqrt, GHASH, a small socket client, then the three steps above.

## Flag

```
0xV01D{n0nce_upon_a_t1m3_th3_s34l_w4s_f0rg3d_zpk6qjorjkchkoj53c8pztqmi2}
```
