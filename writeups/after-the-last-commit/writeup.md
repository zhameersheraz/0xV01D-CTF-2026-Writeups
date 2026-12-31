# After the Last Commit

**Category:** Forensics · **Difficulty:** Hard · **Points:** 272 · **Author:** 0xCicada · 153 solves

A SQLite database seized mid-flight, plus its detached WAL. Replaying the 33 WAL frames gives 17 committed states; the first one that contains the event `PURGE` is the cleanup, and the state immediately before it still has the 17 `authorized` dispatch rows the live view no longer shows.

## Challenge

> The dispatch terminal was seized while SQLite was still running. The final live view hides the outbound batch. Find the committed state before the cleanup.
>
> Flag format: 0xV01D{...}

![the After the Last Commit challenge dialog](assets/after-last-commit/01-challenge.png)

Handout: `After the Last Commit.zip` (11,317 bytes, SHA-256 `bc78aee94b3994af4dfc3b1cd815d774cfc94575941ea0353c24ce8ba4c9313a`) with three files:

| file | bytes | SHA-256 | what it is |
| --- | --- | --- | --- |
| `README.md` | 684 | `2ab68c6a…27f825` | the recovery notes and the flag recipe |
| `dispatch.sqlite` | 20,480 | `9eb558a9…825810` | the base database: 5 pages of 4096 bytes, WAL mode |
| `journal.bin` | 135,992 | `8c94923a…ed4880` | the detached WAL: 32-byte header + 33 frames of 24 + 4096 bytes |

The README explains the job:

> Work on copies. The bundle contains a SQLite database and a detached WAL. The cleanup transaction is the first committed state containing event `PURGE`. Find the committed database immediately before that transaction. The relevant rows are dispatch entries with status `authorized`, sorted by dispatch_id. Join their codes using colons, SHA-256 that exact string, and wrap the first 32 lowercase hex digits in `0xV01D{...}`. A WAL frame with nonzero database size marks a commit boundary.

## Solution

### The base database

`dispatch.sqlite` is 5 pages of 4096 bytes; its header says page size 4096 and write/read format version 2 (WAL mode). Two tables:

- `dispatch(dispatch_id integer primary key, status text, code text)`: 150 rows, all `pending`, each with a 24-hex `code`; root page 2, leaves at pages 4 and 5;
- `events(name text)`: empty; root page 3.

### The WAL

`journal.bin` starts with the 32-byte WAL header: magic `0x377f0682` (little-endian checksums), version 3007000, page size 4096, checkpoint sequence 1, salts `8187bc84` / `f7d2ea51`, and a checksum that validates. After it come 33 frames, each a 24-byte frame header + one 4096-byte page:

- frame header: page number (u32 BE), **database size in pages after the commit** (u32 BE; `0` = not a commit), salt-1, salt-2, checksum-1, checksum-2;
- the checksum chain covers the previous checksum + the frame's header bytes 0..7 + the page data; all 33 frames pass.

The frames only ever touch pages 3 (events), 4 and 5 (the two dispatch leaves). 17 of them carry `dbsize = 5`, so they close a transaction: frames 1, 3, 5, …, 27, 28, 31 and 32.

![the WAL header and the 33 frames, with the 17 commit boundaries marked](assets/after-last-commit/02-wal.png)

### The 17 committed states

Replaying is simple: start from the 5 base pages, overwrite page `pgno` with each frame's page, and every time `dbsize != 0` snapshot the first 5 pages and open them with SQLite.

![the 17 committed states: events added, authorized/pending rows, and where the purge happens](assets/after-last-commit/03-commits.png)

| commits | events added | authorized rows | what happens |
| --- | --- | --- | --- |
| 1-14 | `handover-0` … `handover-13` | 1 → 14 | each commit appends one event and flips one more row to `authorized` |
| **15** (frame 28) | - | **17** | three more rows flip to `authorized` (14 → 17), page 5 only: **the state just before the purge** |
| **16** (frame 31) | **`PURGE`** | 0 | the cleanup: events gains `PURGE`, dispatch loses all 17 `authorized` rows (150 → 133 rows) |
| 17 (frame 32) | `SHIFT_CLOSED` | 0 | the final live view: 133 pending rows, nothing authorized left |

The first committed state containing `PURGE` is **commit 16**, so the committed database immediately before that transaction is **commit 15** (frame 28). In the live WAL (commit 17) the outbound batch is gone, which is exactly what "the final live view hides" means.

### The state before the cleanup

Commit 15 has 17 rows with `status = 'authorized'`; sorted by `dispatch_id`:

![the 17 authorized rows of commit 15, the colon join, the SHA-256 and the flag](assets/after-last-commit/04-state.png)

```
a4206d552f67f542db4ddcc8:3cbe04a0c5c633444400f349:31b9a3e91da12ffc8017677f:ba01f6614a8ac3369e7ae716:d8ece438891cfc0039359956:ac6a38813cc35e5662bbf921:7b98115b66fa1dee5c809880:c4cd6e3c8e5a38ff2be3da28:cc750ba5b4f68b7973982307:db04f5bb29a4a2fcea23c6fb:1682344d994fdeee773707f2:21f2bc78aa34e5bd80f191dc:1ba2c38705e7f92f29cd5a8d:d8133edc6ffe5893c9d775fe:88e6c4cfd545f45e522d3c98:4b0d060bb785236a66f950f9:838a28df85e11316c90b88d9
```

17 × 24 hex digits + 16 colons = 424 characters. SHA-256:

```
0829d0d84110ecbe51558bce4fea56c250af767914dff40561245c8e01a0aa3b
```

First 32 lowercase hex digits → `0xV01D{0829d0d84110ecbe51558bce4fea56c2}`.

### The script

`solve.py` reads the WAL header, validates the checksum chain frame by frame while replaying pages onto the base image, snapshots every commit (`dbsize != 0`), stops at the first state whose `events` table contains `PURGE`, and takes the authorized rows from the state before it.

![solve.py: WAL header → checksum chain → replay frames → commit states → first PURGE → previous state → colon join → SHA-256 → flag](assets/after-last-commit/05-script.png)

```
$ python solve.py
commits scanned : 16 · first PURGE commit is #16 (frame 31)
state before it : #15 (frame 28) · last event handover-13 · authorized 17
joined          : a4206d552f67f542db4ddcc8:3cbe04a0c5c633444400f3 ... (424 chars)
sha256          : 0829d0d84110ecbe51558bce4fea56c250af767914dff40561245c8e01a0aa3b
flag            : 0xV01D{0829d0d84110ecbe51558bce4fea56c2}
$ printf '%s' "$(cat joined.txt)" | sha256sum
0829d0d84110ecbe51558bce4fea56c250af767914dff40561245c8e01a0aa3b *-
```

![rendered transcript: solve.py and an independent sha256sum](assets/after-last-commit/06-solver.png)

## Flag

```
0xV01D{0829d0d84110ecbe51558bce4fea56c2}
```
