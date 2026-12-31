# Sector 33 Is Missing

**Category:** Forensics · **Difficulty:** Hard · **Points:** 275 · **Author:** 0xCicada · 151 solves

A 1.44 MiB FAT12 floppy after a format: the FAT is cleared, the first data sector is zeroed, and the only surviving map of the deleted export is a 16-byte recovery footer inside each fragment. Follow the `next` pointers from the root entry's start cluster, check CRC32 at every hop, and the 11,611-byte JSON comes back together: 24 real fragments among 224 footer-bearing sectors.

## Challenge

> The audit clerk formatted a floppy backup after the depot outage. The on-disk root directory and recovery annotations survived.
>
> Flag format: 0xV01D{...}

![the Sector 33 Is Missing challenge dialog](assets/sector33/01-challenge.png)

Handout: `Sector 33 Is Missing.zip` (114,694 bytes, SHA-256 `59ca59c75578abdf5698965bc7fc2d3332dbf12c121cd3e977b561d4e1e5e5f8`) with two files:

| file        | bytes     | SHA-256            | what it is                                    |
| ----------- | --------- | ------------------ | --------------------------------------------- |
| `README.md` | 888       | `c9fb7900…afa1568` | the recovery notes and the flag recipe        |
| `depot.img` | 1,474,560 | `9c08adab…70b00da` | the formatted floppy image (2880 × 512 bytes) |

The README explains the recovery:

> Treat depot.img as a 1.44 MiB FAT12 volume. The root directory contains the deleted short-name export. Read its start cluster and length. Its FAT chain was cleared, but the recovery shim stored a footer in each 512-byte fragment: bytes 496 onward contain magic `DPOT`, next cluster (u16 LE), used bytes (u16 LE), fragment CRC32 (u32 LE), then 4 reserved bytes. Cluster 0 terminates the chain. Validate CRC32 over the used bytes at the start of every fragment. The root file length is the total logical payload length. The reassembled export is UTF-8 JSON. Collect value from rows with disposition verified and join by colon in ascending event order. SHA-256 and wrap the first 32 lowercase hex digits in `0xV01D{...}`.

## Solution

### The volume

The boot sector's BPB says: 512 bytes per sector, 1 sector per cluster, 1 reserved sector, 2 FATs of 9 sectors each, 224 root-directory entries (14 sectors), 2880 sectors, media `0xF0`: a plain 1.44 MiB floppy.

- sector 0: boot
- sectors 1-9 and 10-18: FAT1 and FAT2, **cleared** (`f0 ff ff` then zeros: only the media byte and the end-of-chain markers for clusters 0 and 1 remain)
- sectors 19-32: root directory
- sectors 33-2879: data area, clusters 2-2847 (cluster → sector: `sector = 33 + (cluster - 2) = cluster + 31`)

Sector 33 (cluster 2, the very first data sector) is all zeros: the "missing" sector of the title.

![the FAT12 volume layout and the 16-byte recovery footer of one fragment](assets/sector33/02-layout.png)

### The root directory entry

The root directory at offset 9728 (`0x2600`) holds a single deleted entry; the next entry begins with `0x00`:

```
e5 45 43 4f 56 45 52 20  4c 4f 47 20 00 00 00 00   .ECOVER LOG ....
00 00 00 00 00 00 53 07  5b 2d 00 00 00 00 00 00   ......S.[-......
```

- byte 0 = `0xE5`: deleted; the original first letter (`R`) is gone
- bytes 1-10 = `ECOVER LOG` → **RECOVER.LOG**, 8.3 name
- byte 11 = `0x20`: attribute archive
- bytes 26-27 = `53 07` → start cluster `0x0753` = **1875**
- bytes 28-31 = `5B 2D 00 00` → size `0x2D5B` = **11611** bytes

The FAT cannot help (it is cleared), so the chain has to come from the footers.

![the deleted root directory entry: RECOVER.LOG, cluster 1875, 11611 bytes, and the cleared FAT](assets/sector33/03-rootdir.png)

### The footer chain

Each 512-byte cluster is one fragment: bytes 0-495 are payload, and bytes 496-511 are the footer: `DPOT` magic, next cluster (u16 LE), used bytes (u16 LE), CRC32 of the used bytes (u32 LE), 4 reserved bytes.

Start at cluster 1875 and hop:

```
1875 → 454 → 649 → 147 → 294 → 1502 → 1064 → 2022 → 391 → 1062 → 2365 → 1654
     → 1178 → 1486 → 2075 → 2382 → 1079 → 1020 → 67 → 1074 → 1505 → 1225 → 1436 → 718 → 0
```

- 24 fragments, every magic is `DPOT`, every CRC32 matches its payload;
- the first 23 fragments use 496 bytes, the last (cluster 718, next 0) uses 203;
- `23 × 496 + 203 = 11,408 + 203 = 11,611` bytes, exactly the root entry's length.

The catch: **224 sectors** in the image carry a `DPOT` footer, not 24. The other 200 are decoys (random payloads with a forged footer) and every one of them fails the CRC32 check. Carving by magic alone gives 224 candidates; validating CRC32 and following `next` from cluster 1875 leaves exactly the 24 real fragments.

![the disk map (2880 sectors) and the 24-fragment chain](assets/sector33/04-chain.png)

### The export

The 11,611 bytes are UTF-8 JSON: a list of 140 rows, each `{"disposition", "event", "value"}`. 20 rows are `verified`, 120 are `unresolved`; their events interleave over 0-139 and their values look identical, so the disposition is the only filter. The verified events are 0, 7, 14, …, 133: 20 rows.

![the 20 verified rows, the colon join, the SHA-256 and the flag](assets/sector33/05-recovered.png)

Collect `value` from the verified rows in ascending event order and join by colon:

```
a16f28dc0804a23360416047e499e07c:3fe9911ae074feaca86f71261fbf72ee:92d2f7691f349c343dff87ad5b6ad2c8:64d44eac8d8ac51042ecbd49b700ff2b:48c8ab42ac3e64e6973d1b4c8c2c62a6:c12a4b7768e60bd6980f1d15a7d4e87d:4490af133a3c6ef8c022e1b5bbabc973:90658e6415489175b8046f0cafeb641c:c35108247187fbc0d7d01c2de1096646:54ee60c38840944b7205e0c3cb4b73ef:aaafc1d91a062056a77d511c4aa7834a:6f160b27fd35725adaa0a0e83c48bd45:56dd80d50b4a78987951e7c6ceb8750d:cb7275301a54b43240e17f321bb2ca21:44104732568d1a9f70d7482f7a8c1d08:01145de07de7bf36f4a16207c9772ca3:d84d8c7674a9937c68401ee4314447aa:8c3153b2b19eaec863e8f08e419c6ee2:6164fe696f86a1072fa916e7f3f388f2:4b6cb116b4ea4cf29fdc33ce9f336103
```

That is 20 × 32 hex digits + 19 colons = 659 characters. SHA-256:

```
16c8344d1ed6b826b7a5b39ce71c6d6a77f6a9850178d7bba3b0b5ab0f7a9c07
```

First 32 lowercase hex digits → `0xV01D{16c8344d1ed6b826b7a5b39ce71c6d6a}`.

### The script

`solve.py` parses the BPB, reads the deleted root entry, follows the `DPOT` chain with CRC32 validation at every hop, asserts the payload length equals the root size, decodes the JSON, filters the verified rows, sorts by event, joins the values and hashes.

![solve.py: root entry → DPOT footer chain with CRC32 → JSON → verified rows → colon join → SHA-256 → flag](assets/sector33/06-script.png)

```
$ python solve.py
root entry : b'\xe5ECOVER LOG' start cluster 1875 size 11611
fragments  : 24 payload 11611 of 11611
rows       : 140 verified 20
sha256     : 16c8344d1ed6b826b7a5b39ce71c6d6a77f6a9850178d7bba3b0b5ab0f7a9c07
flag       : 0xV01D{16c8344d1ed6b826b7a5b39ce71c6d6a}
$ printf '%s' "$(cat joined.txt)" | sha256sum
16c8344d1ed6b826b7a5b39ce71c6d6a77f6a9850178d7bba3b0b5ab0f7a9c07 *-
```

![rendered transcript: solve.py and an independent sha256sum](assets/sector33/07-solver.png)

## Flag

```
0xV01D{16c8344d1ed6b826b7a5b39ce71c6d6a}
```

