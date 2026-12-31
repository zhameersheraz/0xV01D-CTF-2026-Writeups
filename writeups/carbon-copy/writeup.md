# Carbon Copy

**Category:** Forensics · **Difficulty:** Medium · **Points:** 100 · **Author:** 0xV01D · 64 solves

A 9 MiB raw sector image of a FAT16 volume called PRESS-09. The station's SQLite database still has its schema but an empty `receipts` table; the rows survive in the deleted journal and in a pool of thermal-recorder sectors. Each receipt describes one 96-column stripe of a printed line. Reassembling the 38 production stripes and turning the strobe/bus samples into dots gives a 960 x 32 bitmap that reads the flag.

## Challenge

> A production slip disappeared during a maintenance shift. After the outage, the print queue appeared empty. The technician acquired a raw sector image before running repairs. Recover the exact line printed on the production slip.
>
> The flag has the form `0xV01D{...}`. The body contains uppercase ASCII letters, digits and underscores. The letters I and O do not occur in the body.
>
> Work offline on a copy of press09.img. The evidence is synthetic. No external service or proprietary software is required. Verify the image against SHA256SUMS before analysis.

Handout: `carbon-copy.zip` with `README.md`, `SHA256SUMS` and `press09.img` (9,437,184 bytes, SHA-256 `7b68244b25fad81978611df1af12b3d20b5f2209d33975f8bab0631001abef72`). The image hash matches `SHA256SUMS`.

![the Carbon Copy challenge dialog](assets/carbon-copy/01-challenge.png)

## Solution

### The image

`press09.img` is 18,432 sectors of 512 bytes. LBA 0 is an MBR with one partition entry: type `0x06`, start LBA 2048 (`0x100000`), 16,384 sectors. The volume is FAT16: 512-byte sectors, one sector per cluster, two FATs of 64 sectors, 512 root entries, volume label `PRESS-09`.

The root holds three live files and one deleted entry:

| name | cluster | size | notes |
| --- | --- | --- | --- |
| `STATION.DB` | 13653 | 3072 | SQLite, schema and log only |
| `SERVICE.TXT` | 4475 | 1452 | field reference for the recorder and the carriage |
| `SHIFT.LOG` | 10607 | 136 | shutdown notes |
| `STATION.WAL` | 40 | 23088 | deleted, first byte `0xE5`, FAT chain zeroed |

`SHIFT.LOG` says `23:49:40 Station shutdown interrupted between mirror writes.` and `23:49:41 Last journal removed by cleanup. Do not run repair on evidence.`

![the image: one FAT16 volume, a deleted WAL, a sector pool](assets/carbon-copy/02-disk.png)

### STATION.DB and the deleted WAL

`STATION.DB` has two tables: `log(event TEXT)` with two rows, and `receipts(roll, tile, pass, reel, first_seq, blocks, skip, direction, edge, pins, active)` with no rows. The log names the rolls: `production roll V-731; test rolls V-713, V-137`, and `pending receipts replaced after each carriage batch`.

The deleted `STATION.WAL` still starts with a real SQLite WAL header: magic `0x377f0682`, format `3007000`, page size 1024, salt `0x6f2e85d1` / `0x238e755f`. The rest of its clusters were reused by the recorder pool, so the journal is no longer contiguous. Searching the image for the salt pair finds 22 frame headers: 21 for page 2 (the `receipts` leaf page) and one for page 3 (the `log` leaf page), all with `commit = 3`.

Most of the 1024-byte pages are zeroed except for the page header. The 6-row receipt batches survive as fragments: ordinary SQLite records in groups of six, plus a few single records. Scanning the image for the `V-7xx` roll strings recovers 116 unique receipts. 38 of them are valid `V-731` production stripes and together cover 38 of the 40 `(tile, pass)` pairs; only `(6, 0)` and `(8, 1)` are missing.

![the WAL: 22 frame headers, receipts in page-2 fragments](assets/carbon-copy/03-wal.png)

### SERVICE.TXT

The field reference explains both halves of the evidence. The recorder writes 512-byte `DAQ2` blocks: `DAQ2`, `reel` (u16), `sequence` (u16), CRC-32 of bytes 32..511, 20 reserved bytes, then 480 bytes of 240 unsigned sample pairs `[strobe, pin bus]`. The carriage notes give the decoding rules:

- join a receipt's blocks before detecting edges; threshold 128;
- `R` / `F` = rising / falling; latch the bus at the first sample after the transition;
- ignore the first `skip` latches, only the next 96 fire;
- direction `R` travels left to right, `L` right to left; tiles start at zero on the left; four sweeps interlace in a tile;
- `pins` lists the physical pin for bus bit 0 through bit 7; a bit matching `active` leaves ink; row 0 is at top; physical pin `p` on sweep `s` prints at row `4*p + s`; pass = sweep;
- head: 960 columns x 32 rows; 24 dots per character, 5 x 7 cells at 4 dots per cell, 2-dot vertical margin, centred.

The recorder pool is independent of the filesystem, which is why the deleted WAL clusters and the pool share the same sectors. There are 612 `DAQ2` blocks at sector starts. Checking the CRC-32 of bytes 32..511 leaves 477 valid unique `(reel, seq)` blocks; 135 keys have a second copy with a bad CRC, so the valid copy is kept and the corrupt one ignored.

### Decoding the stripes

For each valid `V-731` receipt:

1. Join `blocks` blocks on `reel`, starting at `first_seq` (sequence wraps at 65536).
2. Walk the strobe byte; on the requested edge, latch the bus byte of that sample.
3. Drop the first `skip` latches and keep the next 96.
4. For fire `k`, the column is `96*tile + k` for `R` or `96*tile + 95-k` for `L`.
5. For bus bit `b` from 0 to 7: if bit `b` equals `active`, set ink at row `4*pins[b] + pass`.

Each receipt paints 96 columns x 8 rows of the 960 x 32 head; the 38 stripes fill 10 tiles across 4 sweeps. The two missing stripes blank rows 0, 4, ..., 28 in tile 6 and rows 1, 5, ..., 29 in tile 8, which thins one row of each 4-dot cell there but leaves every glyph readable.

![the receipt: blocks -> edges -> 96 fires -> 96 x 8 dots](assets/carbon-copy/04-decode.png)

The 24-dot cells are 5 x 7 glyphs at 4 dots per cell. Sampling the 4 x 4 dot blocks gives the 40 characters, with three spaces of padding on each side:

```
   0xV01D{P4P3R_TR41L_93K7_W6F2_C8X5}   
```

The zero is slashed, the `x` is lowercase, the `1` has a serif, and the body uses neither `I` nor `O`, so nothing is ambiguous.

![the production slip: 960 x 32 dots, 40 characters](assets/carbon-copy/05-print.png)

### The script

`solve.py` does the whole static pass: verify the image hash, list the FAT16 root, keep the valid `DAQ2` blocks, recover the receipts, decode the 38 `V-731` stripes into a 960 x 32 bitmap, match the 5 x 7 glyphs, and print the line and the flag.

![solve.py: keep valid DAQ2 blocks, decode edges, stamp dots, print the line](assets/carbon-copy/06-script.png)

The rendered run of `python3 solve.py img/press09.img`:

![rendered transcript: solve.py prints the recovered line and the flag](assets/carbon-copy/07-solver.png)

## Flag

```
0xV01D{P4P3R_TR41L_93K7_W6F2_C8X5}
```
