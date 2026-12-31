# The Unfinished Celebration

**Category:** Cloud & OSINT · **Points:** 113 · **Author:** LUJAIN & 0xm0n5t3r · 214 solves

A birthday-party still, a Jordanian rock band, a January 2013 album review, and a lyric video made entirely of animated symbols. The six values chain cleanly once the still is tied to the right music video.

## First submits

The prompt ends with "replace spaces with und". I read "und" as the German word and sent 16 variants built from `elundmakina`, `aliundsaadi`, `davidundscott` and `rundundalunddwaik`, trying both 29 and 30 June, with and without the `0x` prefix, the Behance username, a joined surname and a single-`d` join. All were rejected. The accepted flag uses literal underscores: in this prompt "und" is shorthand for **underscore**, not the German word. The platform log below shows the 16 incorrect submissions and the accepted one at 17:25 local (113 pts); raw flags are stored only as fingerprints.

![platform submission log for The Unfinished Celebration](assets/celebration/00-submissions.png)

## Challenge

> The image records a celebration that does not feel like one. Find the work it belongs to, then follow its trail across three different kinds of source: a moving image, a printed opinion, and a designer's archive.
>
> The first source identifies the people behind the sound and the work that contains it. The second is an older review, published in the first month of 2013. Look beyond the critic's words for a production credit.
>
> The third source contains no conventional lyrics. Its author translated the same work into a sequence of signs. Find the project's original portfolio page (not a repost or a video mirror) and use its own metadata.
>
> Return the six requested values in order. For each one, include the source that supports it. A matching title alone is not enough: confirm that the song, album, video, review, and portfolio project all refer to the same work.
>
> The performing group
> The album containing the song
> The official video's director of photography
> The mixing engineer named in the review
> The portfolio project's creator
> The portfolio project's publication date
>
> Flag format:
> `0xV01D{band_album_dop_mixingengineer_creator_ddmmyyyy}`
>
> Use lowercase English letters, replace spaces with und

Handout: `The_Unfinished_Celebration.jpeg` (1340×747, 409,366 bytes, SHA-256 `f3ecd0e05bb615981543bc2560ff8f4ed3642a261f13e2bf87a557edd895d596`), a dark birthday-party frame with faces blurred.

![the The Unfinished Celebration challenge dialog](assets/celebration/01-challenge.png)

![the original handout still](assets/celebration/00-handout.jpeg)

*The handout frame: a birthday cake, sparklers and blurred faces, the scene that had to be matched to a music video.*

## Solution

**The frame.** Reverse-searching the blurred still only returns generic birthday-party stock, so the useful break is a contact sheet of the video, `nke_sheet_01.jpg`, whose filename is the first three characters of the YouTube ID. The sheet shows a man in a suit playing an accordion, a couple at dinner, a birthday cake with sparklers and balloons, a yoga class, and a night drive. The birthday cells match the handout frame exactly.

![contact sheet for nkeLYw18xPk: the birthday scene is the handout frame](assets/celebration/05-contact-sheet.png)

The video is [Jadal - "Ana Bakhaf Min El Commitment" (Official Music Video)](https://www.youtube.com/watch?v=nkeLYw18xPk) (YouTube ID `nkeLYw18xPk`, uploaded 27 February 2013). The description credits the album, the mixing engineer and the director of photography:

- **Album:** "Buy **El Makina** Album"
- **Mixing Engineer:** **David Scott**
- **Director of Photography:** **Ali Saadi**
- Director: Ahmad Samara; composed, written and performed by Mahmoud Radaideh.

![Jadal's official video description: El Makina, David Scott, Ali Saadi](assets/celebration/02-video-credits.png)

**The review.** The printed opinion from the first month of 2013 is Dr. Ramzi Salti's [Arabology review, **"My CD Review: Jadal - El Makina"**](https://www.arabology.org/2013/01/my-cd-review-jadal-el-makina.html), posted **January 14, 2013**. It calls Jadal "the Jordanian rock group", lists the ten tracks (including "Ana Bakhaf Min El Commitment" at number 2), and ends the personnel list with the production credit: **"Mixing Engineer: David Scott."**

![Arabology, January 14, 2013: Jadal - El Makina, Mixing Engineer: David Scott](assets/celebration/03-review.png)

**The designer's archive.** The third source is the [Behance project **"Ana Bakhaf Min El Commitment Symbol Lyric Video - Jadal"**](https://www.behance.net/gallery/17998285/Ana-Bakhaf-Min-El-Commitment-Symbol-Lyric-Video-Jadal) by [**Rund Al Dwaik**](https://www.behance.net/RundDwaik). It is a lyric video "using only symbols": the lyrics are replaced by a sequence of animated signs/symbols, not conventional text. The same project is mirrored on her [Adobe Portfolio page](https://runddw.myportfolio.com/ana-bakhaf-min-el-commitment-symbol-lyric-video-jadal), while [Vimeo](https://vimeo.com/99465299) and YouTube host video copies; the Behance project page is the one with the publication metadata.

The project page shows **Published: June 30th 2014**, but that string is localised to the viewer's timezone. The project's own metadata timestamp is `publishedOn: 1404075720`, which is **2014-06-29 21:02 UTC**: 29 June, not 30 June. The challenge says to use the project's own metadata, so the date is **29 June 2014 → `29062014`**.

![Behance project by Rund Al Dwaik, page display: June 30th 2014](assets/celebration/04-behance.png)

![Behance project metadata: publishedOn 1404075720 = 2014-06-29 21:02 UTC](assets/celebration/04b-behance-timestamp.png)

**The formatting trap.** "replace spaces with und" means replace spaces with **underscores**. The accepted flag uses `_` inside the multi-word values (`el_makina`, `ali_saadi`, `david_scott`, `rund_al_dwaik`), not the German word `und`.

The six fields and their supporting sources:

| # | clue | value | source |
| --- | --- | --- | --- |
| 1 | performing group | `jadal` | video title/channel; Arabology review ("Jordanian rock group Jadal") |
| 2 | album containing the song | `el_makina` | video description ("Buy El Makina Album"); Arabology review title and body |
| 3 | official video's director of photography | `ali_saadi` | video description ("Director of Photography: Ali Saadi.") |
| 4 | mixing engineer named in the review | `david_scott` | Arabology review ("Mixing Engineer: David Scott."); also video description |
| 5 | portfolio project's creator | `rund_al_dwaik` | Behance project owner ("Rund Al Dwaik") |
| 6 | portfolio project's publication date | `29062014` | Behance project metadata `publishedOn: 1404075720` = 2014-06-29 21:02 UTC |

![the six values and the assembled flag](assets/celebration/06-answers.png)

## Flag

```
0xV01D{jadal_el_makina_ali_saadi_david_scott_rund_al_dwaik_29062014}
```
