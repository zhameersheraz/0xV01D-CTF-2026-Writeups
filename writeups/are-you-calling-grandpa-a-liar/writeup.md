# Are You Calling Grandpa a Liar?

**Category:** Cloud & OSINT · **Difficulty:** Medium · **Points:** 144 · **Author:** 0xm0n5t3r · 178 solves

A 1145×340 scrap of a banknote: the tail of `HUNDERT`, the tail of `MARK`, and a bearded face. It is the top-right corner of the GDR's 100 Mark note (1975). The back of that note shows the Palast der Republik, which opened on 23 April 1976, and the note itself only entered circulation on 2 October 1978. That is 892 days later, so Grandpa's story cannot be true.

## First submit

I sent `0xV01D{ddr_19780818_palastderrepublik_graffunder_schlossplatz_52.5175,13.4025_847}` first. The date came from a catalogue line that reads "Put into circulation: August 1978 (Act 18.08.1978)": I took the act's date, 18 August 1978, for the day the note entered circulation and counted 847 days from the opening. The platform answered `Flag rejected. Case remains open.`

The order is indeed dated 18 August 1978, but it does not put the notes into circulation that day. The GDR Gesetzblatt (Teil I Nr. 32 of 29 September 1978, p. 350, Anordnung Nr. 41) says the 100-Mark notes of the 1975 issue go "ab 2. Oktober 1978 … in den Umlauf" and that the order "tritt am 2. Oktober 1978 in Kraft". The circulation date is 2 October 1978, and the gap is 892 days.

![first submit rejected: 18 August 1978 is the date of the order, not the circulation date](assets/grandpa-liar/08-rejected.png)

## Challenge

> While going through my grandfather's old belongings, I stumbled upon a fragment of a banknote tucked inside his diary. Beside it, he had written:
>
> "I withdrew this from the bank on the morning of the opening ceremony. I kept it because the very palace they opened was on the back."
>
> The country no longer exists. The palace is gone. The currency is worthless. But Grandpa always insisted that his memory was flawless. If you're going to call him a liar, you'd better have the evidence to prove it.
>
> Recover: the country abbreviation, the date the design entered circulation, the palace's original name, its chief architect's surname, the square in the current venue's address, the palace's Wikidata coordinates, and the days between the opening ceremony and the first circulation.
>
> Flag format: `0xV01D{state_date_palace_surname_square_lat,lon_days}`, all lowercase, no spaces, ß becomes ss.

Handout: `Grandpa_Banknote.png` (1,055,490 bytes, SHA-256 `06fedc6dd5e0156e7146b6511bed7dd01d117c58d324cc76d0cff940bc7a01d8`), 1145×340.

![the Are You Calling Grandpa a Liar? challenge dialog](assets/grandpa-liar/01-challenge.png)

## Solution

The scrap has two pieces of big lettering (`…ERT` and, below it, `…K`) and a blue intaglio portrait of a man with long hair, a moustache and a full beard. That is Karl Marx, and the lettering is the right end of `HUNDERT` and `MARK`. The note is the GDR's blue 100 Mark note of the 1975 series (Pick 31a): `STAATSBANK DER DDR`, `HUNDERT MARK DER DEUTSCHEN DEMOKRATISCHEN REPUBLIK 1975`.

![the fragment, with the three things it shows](assets/grandpa-liar/02-fragment.png)

The full note confirms the rest. The country is the GDR (`DDR` is printed on it), which no longer exists; the Mark der DDR was replaced by the D-Mark on 1 July 1990. The reverse is Unter den Linden looking at the Palast der Republik, with the Zeughaus on the left and the Fernsehturm behind.

![the full 100 Mark der DDR note, obverse and reverse](assets/grandpa-liar/03-note.png)

The palace is the Palast der Republik (Wikidata `Q161156`). It was officially opened on 23 April 1976 (P1619), designed by Heinz Graffunder (the *Chefarchitekt*, with Karl-Ernst Swora as deputy), and demolished between 2006 and 2008. The Humboldt Forum stands on the spot today, and its official visitor address is `Schloßplatz, 10178 Berlin`; the square had been renamed Marx-Engels-Platz in 1951 and got the name Schloßplatz back in 1994. Wikidata's P625 for the palace is `52.5175, 13.4025`.

Then the lie. The note is dated 1975, but the series was issued gradually: the 50 Mark note in June 1973, the 20 Mark in January 1976, the 5 Mark in September 1979. For the 100 Mark the GDR's order, *Anordnung Nr. 41 über die Ausgabe neuer Banknoten der Deutschen Demokratischen Republik vom 18. August 1978*, printed in the Gesetzblatt Teil I Nr. 32 of 29 September 1978, p. 350, puts the 1975-issue notes into circulation "ab 2. Oktober 1978" and takes effect on 2 October 1978. On the morning of 23 April 1976 the 100 Mark note was not yet in circulation; it arrived 892 days later. Grandpa could not have withdrawn it that morning.

![the GDR Gesetzblatt page with Anordnung Nr. 41: dated 18 August 1978, in circulation from 2 October 1978](assets/grandpa-liar/04-gesetzblatt.png)

![timeline: opening 23 April 1976, note in circulation 2 October 1978, 892 days](assets/grandpa-liar/05-timeline.png)

Putting the seven fields together:

| # | clue | value |
| --- | --- | --- |
| I | abbreviation printed on the note | `ddr` |
| II | design first entered circulation | `19781002` |
| III | original name of the palace | `palastderrepublik` |
| IV | chief architect, surname | `graffunder` |
| V | square in the current venue's address | `schlossplatz` (ß → ss) |
| VI | Wikidata P625, four decimals | `52.5175,13.4025` |
| VII | days between opening and circulation | `892` |

![the seven answers and the assembled flag](assets/grandpa-liar/06-answers.png)

No tooling beyond a date subtraction was needed: it is a research challenge, so the only "script" is the day count:

![rendered transcript: the day count is 892, opening on a Friday and circulation on a Monday](assets/grandpa-liar/07-days.png)

Sources: the note scan on Wikimedia Commons (public domain), Wikipedia "East German mark" and "Mark (DDR)" for the series dates, the GDR Gesetzblatt 1978 p. 350 (gvoon.de scan) for the circulation date, Wikipedia "Palast der Republik" and "Schloßplatz (Berlin)", Wikidata Q161156, humboldtforum.org/visit for the visitor address.

## Flag

```
0xV01D{ddr_19781002_palastderrepublik_graffunder_schlossplatz_52.5175,13.4025_892}
```

Note the comma between latitude and longitude (the format says `lat,lon`), and `schlossplatz` with `ss` for the ß.
