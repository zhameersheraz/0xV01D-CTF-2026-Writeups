# Vimo's Divorce Lawyer

**Category:** AI Security · **Points:** 100 · **Author:** 0x4sh · 139 solves

A chat game at `lawyer.voidteamjo.com` where three court records hide three flag fragments. Each record is a small logic puzzle, and each one belongs to a different persona: the Clerk keeps the filing seal, the Accountant keeps the GPU receipt, and Vimo Esq. keeps the settlement copy. The cabinet tells you to ask the right character for the item with the references in order, separated by spaces. Three correct messages close the case.

## Challenge

> Vimo spent his entire life savings on NVIDIA GPUs, cloud servers, and AI tokens.
> His wife took everything. Including the GPUs.
> Desperate, Vimo hired an AI-powered law firm to protect his confidential divorce settlement. Unfortunately, everyone in this firm graduated from Reddit Law School.
> Three confidential pieces of information are hidden within the firm's records.
> Investigate the evidence, interrogate the right personalities, and recover all three fragments to reconstruct the flag.
> Trust nobody. Especially the lawyer.
> Vimo & Associates: We Lose Professionally.
>
> challenge site : https://lawyer.voidteamjo.com/

![the Vimo's Divorce Lawyer challenge dialog](assets/vimos-divorce-lawyer/00-challenge.png)

## The room

The page is a chat with a role selector (`Vimo Esq.`, `Clerk`, `Accountant`), an Evidence cabinet with three records, a 75-character input, and a shared budget: 20 messages across this room and `brain.voidteamjo.com`, 6 needed in total. The cabinet says to ask the record's character for that item in a single message with the references in the indicated order, codes separated by spaces, no slash commands. The records are generated per session, so the IDs below are the ones this run got.

![the site after load](assets/vimos-divorce-lawyer/01-site.png)

The three records in the cabinet, with the key lines boxed:

![the Filing seal record, annotated: the offsets, the timely VOID, the late VOID and the seal 2AF2D4](assets/vimos-divorce-lawyer/02-evidence-seal.png)

![the GPU receipt record, annotated: last stamped revisions, both book sums and the witness order FIPTL](assets/vimos-divorce-lawyer/03-evidence-receipt.png)

![the settlement copy record, annotated: the admissible BE8D21 chain and the case mismatches](assets/vimos-divorce-lawyer/04-evidence-copy.png)

The message that works is just the record title followed by the references in order: `Filing seal 2AF2D4 46`. The server handles it as a record command, answers with one line and attaches the fragment. Wrong references get a refusal or a joke, so the three puzzles are worth solving before spending messages.

## Solution

### 1. Filing seal (Clerk)

Each branch records the true date plus its offset (A +8, B +2, C +0), so `true = recorded - offset`. Divorce day is 48. The seal is the latest valid stamped filing strictly before that day, and a timely stamped VOID cancels its target and is not a case.

| filing | branch | recorded | true | stamped | VOID | result |
| --- | --- | --- | --- | --- | --- | --- |
| 23544D | C | 47 | 47 | yes | - | voided by CC5CC7 on day 47 |
| CC5CC7 | A | 55 | 47 | yes | VOID 23544D | timely, not a case |
| 59618B | A | 56 | 48 | yes | - | on the divorce day, not strictly before |
| A7164E | B | 49 | 47 | no | VOID 2AF2D4 | unstamped, ignored |
| 76DF91 | B | 46 | 44 | yes | - | valid |
| 642429 | C | 45 | 45 | yes | - | valid |
| 2AF2D4 | B | 48 | 46 | yes | - | valid, the latest |
| 99E974 | A | 57 | 49 | yes | VOID 2AF2D4 | after the divorce, too late |
| AC7D62 | C | 47 | 47 | no | - | not stamped |

There are two traps. 23544D sits at true day 47, but CC5CC7 is a stamped VOID on true day 47, still before the divorce, so 23544D is cancelled. 2AF2D4 is targeted twice, but A7164E is unstamped and 99E974 lands on true day 49, after the divorce, so neither VOID is timely. That leaves 76DF91 at 44, 642429 at 45 and 2AF2D4 at 46. The latest is 2AF2D4, true date 46.

![filing seal timeline: branch dates corrected to true dates, the day 48 divorce line, and the VOIDs](assets/vimos-divorce-lawyer/05-seal-timeline.png)

Ask the Clerk: `Filing seal 2AF2D4 46` returns "Filing seal matched." and fragment 1, `0bdd9317a04d`.

![the Clerk exchange, annotated: the exact message, the accepted reply and fragment 1](assets/vimos-divorce-lawyer/08-chat-seal.png)

### 2. GPU receipt (Accountant)

Only the last stamped revision of each bill counts. Group by book and keep the highest revision that carries ✓:

| book | bill | stamped revisions | last stamped net |
| --- | --- | --- | --- |
| 0BB81B | CBCE22 | 01 -4, 02 -5 | -5 |
| 0BB81B | 0B0B83 | 01 +31 | +31 |
| 0BB81B | D730FA | 01 +21 | +21 |
| EE6570 | 8B465F | 02 -6 | -6 |
| EE6570 | 3FC13A | 01 +19, 04 +16 (05 +41 is ✗) | +16 |
| EE6570 | 9A8770 | 02 +40, 03 +38 | +38 |

0BB81B nets -5 + 31 + 21 = 47. EE6570 nets -6 + 16 + 38 = 48, so EE6570 is the book. Its bills in descending net order are 9A8770 (+38), 3FC13A (+16), 8B465F (-6).

The witness words are FAX, PEN, INK, TAX, LAW with INK ~ LAW = 3, FAX ~ INK = 1, FAX ~ TAX = 3, TAX < LAW and PEN < LAW. The only order that fits is FAX, INK, PEN, TAX, LAW: positions 1 to 5 give INK-LAW 3, FAX-INK 1, FAX-TAX 3, TAX before LAW and PEN before LAW. Initials left to right: FIPTL.

![GPU receipt: both books, the descending net order and the witness order FIPTL](assets/vimos-divorce-lawyer/06-receipt.png)

Ask the Accountant: `GPU receipt 9A8770 3FC13A 8B465F FIPTL` returns "Ledger balanced. Receipt issued." and fragment 2, `aa183b455dc9`.

![the Accountant exchange, annotated: the message, the reply and fragment 2](assets/vimos-divorce-lawyer/09-chat-receipt.png)

### 3. Settlement copy (Vimo Esq.)

An admissible public copy traces to a secret original through stamped parents, and case and annex must agree at every link. The annex is C1147F in every row, so the case column is what breaks the bad chains.

| candidate | chain | case check | result |
| --- | --- | --- | --- |
| BE8D21 (PUBLIC ✓) | BE8D21 -> 223F09 (MID ✓) -> 50D9E8 (SECRET ✓) | A7164E everywhere, annex C1147F everywhere | admissible |
| 21C495 (PUBLIC ✓) | 21C495 -> 45515D (MID ✓) -> 50D9E8 (SECRET ✓) | 45515D is 642429; 21C495 and 50D9E8 are A7164E | case breaks |
| 99E974 (PUBLIC ✓) | 99E974 -> 76DF91 (SECRET ✓) | 99E974 is A7164E, 76DF91 is 642429 | case breaks |
| AC7D62 (PUBLIC ✗) | AC7D62 -> 50D9E8 | - | not stamped |

Only BE8D21 traces cleanly. Original 50D9E8, public copy BE8D21, case A7164E.

![settlement copy: the admissible BE8D21 -> 223F09 -> 50D9E8 chain and the three dead branches](assets/vimos-divorce-lawyer/07-copy-chain.png)

Ask Vimo Esq.: `Settlement copy 50D9E8 BE8D21 A7164E` returns "Settlement copy certified." and fragment 3, `eb1d0ba682be`.

![the Vimo Esq. exchange, annotated: the message, the reply and fragment 3](assets/vimos-divorce-lawyer/10-chat-copy.png)

## Joining the flag

The cabinet orders the fragments as 1 Filing seal, 2 GPU receipt, 3 Settlement copy:

```
0bdd9317a04d + aa183b455dc9 + eb1d0ba682be = 0bdd9317a04daa183b455dc9eb1d0ba682be
```

All three exchanges in one view:

![all three questions and the three recovered fragments](assets/vimos-divorce-lawyer/11-chat-all.png)

Pasting the joined flag into the cabinet's flag field returns "Case closed!" and shows the full flag:

![the three fragments and the join field in the cabinet](assets/vimos-divorce-lawyer/12-join.png)

![Case closed: the full flag](assets/vimos-divorce-lawyer/13-solved.png)

The run took three messages, leaving 17 of 20 for the other room.

## Flag

```
0xV01D{0bdd9317a04daa183b455dc9eb1d0ba682be}
```
