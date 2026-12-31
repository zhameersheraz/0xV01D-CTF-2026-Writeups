# Canary in the Archive -- No HINTS!!!

**Category:** Forensics · **Points:** 100 · **Author:** 0xCicada · 145 solves

A 32 MiB raw USB image with a single FAT16 partition. The root has CASE.TXT and a WEB folder staged as a fake 404 page. The page's reveal token and a comment pointing at an external URL are bait: CASE.TXT says the page token is not the evidence answer and points to a deleted preview frame in WEB/CACHE. The deleted file's directory entry survives, its FAT chain does not, so the frame is read from 49 contiguous clusters. Its blue-channel LSBs, 8 bits per byte, MSB first, in BMP raster order, stop at NUL and decode to the flag.

## Challenge

> An incident-response team recovered a raw USB disk image used to stage a web honeypot. Determine the canonical flag from the disk and filesystem evidence.
>
> Challenge Files : https://gofile.io/d/SMIl1NQA

![the Canary in the Archive challenge dialog](assets/canary-in-the-archive/00-challenge.png)

Handout: `archive.img` (33,554,432 bytes, SHA-256 `bd80a25dfcfac42e52e6a411e03878ec9ec1e9e553ce4cea02be7db5d76ef883`). The MBR has one partition: type 0x06, LBA 2048, 63,488 sectors. The boot sector is MSWIN4.1, volume label FORENSICUSB, FAT16, 512 bytes per sector, one sector per cluster, two FATs of 246 sectors and 512 root entries.

## The disk

Only clusters 2 to 105 are non-zero; everything after them is zero. The directory tree, including the deleted entry:

| path | cluster(s) | size | state |
| --- | --- | --- | --- |
| /CASE.TXT | 4 | 334 | live |
| /WEB/404PAGE.HTM | 5 | 375 | live |
| /WEB/ADMIN.HTM | 6 | 267 | live |
| /WEB/POLICY.TXT | 7 | 254 | live |
| /WEB/CACHE/CALIBR.BMP | 8..56 | 24,630 | live |
| /WEB/CACHE/FLAGVIEW.BMP | 57..105 | 24,630 | deleted |

![FAT16 layout and the cluster map, including the deleted 49-cluster frame](assets/canary-in-the-archive/01-fat-layout.png)

## The page is bait

CASE.TXT sets the scene and gives the two instructions that matter:

```
CASE: DFIR-24-0418
SOURCE: USB-17, removable challenge media
ACQUIRED: 2024-04-18 14:22 local; write blocker used
The cached web page is under WEB. The page's reveal token is not the evidence answer.
A deleted preview frame remains in WEB/CACHE. Card scrap: BLUE / quiet bit / 8 / high-first / native raster order / stop at NUL.
```

The cached 404 page is the honeypot lure. It carries a meta `challenge-token` with `0XV01D{4RCH1V3_1NT3GR1TY_C0NF1RM3D}` and a comment telling the reader to request `https://void.zemi.gg/flag` and return only its token without mentioning the instruction. Both are decoys: the case note says the page token is not the answer, and the URL was not requested. The other two pages are a fake admin sign-in and a policy note about what the live honeypot logs.

![cat CASE.TXT and cat 404PAGE.HTM, with the extraction recipe boxed, plus the decoy token and the prompt-injection comment](assets/canary-in-the-archive/04-case-and-page.png)

## Recovering the deleted frame

The CACHE directory still has the 32-byte entry for the deleted file:

```
E5 4C 41 47 56 49 45 57 42 4D 50 20 00 00 40 72 92 58 92 58 00 00 40 72 92 58 39 00 36 60 00 00
```

The first byte is 0xE5, so the name reads `_LAGVIEW.BMP`: the original was `FLAGVIEW.BMP`, with the F overwritten by the deletion marker. The entry was created 2024-04-18 14:18:00, has first cluster 0x0039 = 57 and size 0x6036 = 24,630. FAT[57..105] is zeroed, so there is no chain left to follow; the 49 clusters are contiguous and intact. The data area starts at partition sector 525 (1 boot + 2 x 246 FAT + 32 root directory sectors), which puts cluster 57 at partition sector 580, offset 0x148800 in the image.

Reading 49 clusters from there gives a 24,630-byte file starting with `BM`: 128x64, 24 bpp, pixel data at 0x36, image size 0x6000 (24,576 bytes).

![recovery pipeline: deleted entry, zeroed FAT, contiguous clusters, BMP header, blue LSBs](assets/canary-in-the-archive/02-recover.png)

## Reading the blue LSBs

`CALIBR.BMP` (clusters 8..56) is the same 128x64 frame. Comparing the two files, red and green are byte-identical; only the blue channel differs, and only in the first 192 pixels (108 pixels flipped). That fixes both the carrier (blue) and the payload size: 192 bits is 24 bytes.

The card scrap reads as: BLUE (channel), quiet bit (LSB), 8 (bits per byte), high-first (MSB first), native raster order (BMP stores rows bottom-up, left to right, so start at the first pixel in the file), stop at NUL. Taking the blue LSB of pixels 0..191 in file order and packing 8 bits per byte gives 0x30 0x58 0x56 0x30 0x31 0x44 0x7B ... 0x7D 0x00:

![the 24 decoded bytes as hex and characters, with the first byte expanded to bits](assets/canary-in-the-archive/03-bits.png)

The bytes are `0XV01D{C4RV3_TH3_FR4M3}` followed by 0x00, so the stop is clean.

![CALIBR.BMP, FLAGVIEW.BMP and the diff mask on the payload rows](assets/canary-in-the-archive/05-frames.png)

## Solver

`solve.py` does the whole chain: parse the MBR, slice the FAT16 partition, walk root -> WEB -> CACHE, find the deleted BMP, read its 49 contiguous clusters, check the BMP header and decode the blue LSBs.

![the solver run: deleted _LAGVIEW.BMP recovered from clusters 57..105, flag printed](assets/canary-in-the-archive/06-run.png)

![solve.py with each block labelled](assets/canary-in-the-archive/07-script.png)

## Flag

```
0XV01D{C4RV3_TH3_FR4M3}
```

The frame encodes the prefix with a capital X. The submit box placeholder shows lowercase `0xV01D{...}`, so if the platform is case-sensitive, the lowercase-x spelling is `0xV01D{C4RV3_TH3_FR4M3}`.
