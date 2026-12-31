# Who's the Queen

**Category:** Cloud & OSINT · **Difficulty:** Medium · **Points:** 260 · **Author:** 0x0n5t3r · 126 solves

A live photo of a singer and a riddle about a name a crowd was chanting. The singer is Violent Vira; two days after her debut album came out, a Philadelphia crowd chanted "Larry", the internet name of a cat whose real name is Dexter.

## First submit

Five submissions, the first four all `Flag rejected. Case remains open.`; the venue is "The Theatre of Living Arts", and the flag wants the full official name, leading "The" included:

```
REJECTED  0xV01D{theatre_of_living_arts_dexter_15042020_bell_works_1300_rico_revenuecat_shipaton_2026}
REJECTED  0xV01D{theater_of_the_living_arts_dexter_15042020_bell_works_1300_rico_revenuecat_shipaton_2026}
REJECTED  0xV01D{theater_of_living_arts_dexter_15042020_bell_works_1300_rico_revenuecat_shipaton_2026}
REJECTED  0xV01D{theatre_of_the_living_arts_dexter_15042020_bell_works_1300_rico_revenuecat_shipaton_2026}
ACCEPTED  0xV01D{the_theatre_of_living_arts_dexter_15042020_bell_works_1300_rico_revenuecat_shipaton_2026}
```

The other six fields are pinned to their sources: `dexter` (Know Your Meme, Devpost), `15042020` (KYM: the @hobbikats slideshow was posted April 15th, 2020; the Instagram shortcode `B_ANwyFgFly` decodes to 2020-04-15 13:34 UTC), `bell_works` (Ticket Tailor: "Catsbury Park Cat Convention 2026 (Bell Works)"), `1300` (same page: "SUNDAY OCT 11 AT 1PM"), `rico` (Devpost: "we'll call him Rico"), `revenuecat_shipaton_2026` (Devpost "SUBMITTED TO"). The room is the one the WHIP Radio review calls "Theater of the Living Arts", but its official name (setlist.fm, Wikipedia's first sentence, Live Nation) is **The Theatre of Living Arts**, and that is what the flag uses: `the_theatre_of_living_arts`.

![first submit rejected: the venue is spelled Theater of the Living Arts in the source sentence](assets/whos-the-queen/10-rejected.png)

## Challenge

> The queen wasn't the only celebrity that night.
>
> Two days after the release of her debut album, the crowd was chanting a name that belonged to neither her nor her bandmates.
>
> That mysterious celebrity existed long before his internet fame. His journey began with a photograph in 2020 and eventually led to his own video game.
>
> In 2026, he was scheduled to meet his fans in person for the first time.
>
> Meanwhile, somewhere on a hackathon platform, his digital world was taking shape.
>
> Follow his story and recover: the venue where the crowd chanted his name; his original name; the date of the photograph that started it all; the venue of his first meet-and-greet; the scheduled time of that appearance; the name of the playable character in his game; the hackathon to which the game was submitted.
>
> Flag format: `0xV01D{I_II_III_IV_V_VI_VII}`, lowercase, DDMMYYYY for dates, HHMM in 24-hour local time, no punctuation, spaces become underscores.
>
> Perhaps you've been investigating the wrong celebrity all along.

Handout: `Whos_the_Queen.png` (1167×1755, 3,139,749 bytes, SHA-256 `d0aa07cec5ebf88904c5a16aa4b262b5a7cdfe5dbcc55ce3f0b5832f6846f980`), a live photo with no EXIF.

![the Who's the Queen challenge dialog](assets/whos-the-queen/01-challenge.png)

## Solution

**The photo.** The image has no metadata to read, so it is a reverse-image-search job. Yandex returns one name: **Violent Vira** (Amy Gonzalez), the American alternative-rock singer. The "queen" is her, and the name the crowd was chanting is somebody else's.

![the photo, identified as Violent Vira](assets/whos-the-queen/02-photo.png)

**Two days after the debut album.** Violent Vira's debut album *Lover of a Ghost* came out on 14 November 2025. The WHIP Radio review *REVIEW AND INTERVIEW: Violent Vira @ Theater of Living Arts* of her 16 November 2025 show in Philadelphia says it was "just two days after" the release, at the **Theater of the Living Arts**, and that the crowd was "moshing, surfing and **chanting for Larry**". That gives the venue (the article writes *Theater of the Living Arts*; the room's official name is *The Theatre of Living Arts*) and the name: Larry.

![WHIP Radio review: 16 November 2025, Theater of the Living Arts, chanting for Larry](assets/whos-the-queen/04-whip.png)

**Who is Larry.** "Larry" (and "Evil Larry") is the internet name of **Dexter**, a black oriental shorthair cat owned by Tina Gonzalez (@hobbikats). The photo that started it all was posted by @hobbikats on **April 15th, 2020** (Know Your Meme): a slideshow of Dexter, including the deadpan stare that became the meme. The internet renamed him in late 2024; the name is not the owner's, not the band's, and not Violent Vira's.

![Know Your Meme: Dexter, posted by @hobbikats on April 15th, 2020](assets/whos-the-queen/05-kym.png)

![Dexter, the face behind Evil Larry](assets/whos-the-queen/03-dexter.png)

**The 2026 meet-and-greet.** Evil Larry's first-ever meet-and-greet was at the Catsbury Park Cat Convention at **Bell Works** in Holmdel, New Jersey. The convention's Ticket Tailor page gives the scheduled slot: "EVIL LARRY WILL BE AVAILABLE FOR HIS FIRST EVER MEET AND GREET APPEARANCE ON SUNDAY OCT 11 AT **1PM**". 1 PM in 24-hour time is 1300.

![Ticket Tailor: Sunday Oct 11 at 1PM, Bell Works](assets/whos-the-queen/06-tickettailor.png)

**The game and the hackathon.** *Evil Larry Escape* is a mobile runner starring the cat (launched 24 September 2026). Its Devpost page (`devpost.com/software/evil-larry-escape`) says "You play an orange cat (we'll call him **Rico** …). Rico runs through my neighborhood while I make his life difficult.": the playable character is Rico. The same page lists the hackathon it was submitted to: **RevenueCat Shipaton 2026** (the "Entering …" line and the Devpost event link; the App Store/Play listing alone does not mention it).

![Devpost: playable character Rico, submitted to RevenueCat Shipaton 2026](assets/whos-the-queen/07-devpost.png)

The whole chain on one timeline:

![timeline: photo 2020, album and chant 2025, game and meet-and-greet 2026](assets/whos-the-queen/08-timeline.png)

The seven fields:

| # | clue | value |
| --- | --- | --- |
| I | venue where the crowd chanted his name | `the_theatre_of_living_arts` |
| II | his original name | `dexter` |
| III | date of the photograph that started it all | `15042020` |
| IV | venue of his first meet-and-greet | `bell_works` |
| V | scheduled time of that appearance | `1300` |
| VI | name of the playable character in his game | `rico` |
| VII | hackathon the game was submitted to | `revenuecat_shipaton_2026` |

![the seven answers and the assembled flag](assets/whos-the-queen/09-answers.png)

## Flag

```
0xV01D{the_theatre_of_living_arts_dexter_15042020_bell_works_1300_rico_revenuecat_shipaton_2026}
```

The venue's official name is "The Theatre of Living Arts" (TLA); the leading "The" and the British "Theatre" are part of the flag. The meet-and-greet venue is Bell Works (the convention is the Catsbury Park Cat Convention, held there).
