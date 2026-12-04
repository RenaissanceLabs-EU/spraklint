# Backlog

Raw ideas for features, one a line, not yet judged or built. Each says where
it comes from. An idea leaves this file when it becomes a feature or is dropped.
Where a date stands alone, it is the day the source was read.

## TT-språket (tt-spraket.tt.se, read 2026-12-04)

Rules seen on the nine pages read, and left out because a regex cannot tell
the right use from the wrong:

- "5–600 kronor" for "500–600": a range from 5 to 600 is also right.
- "MR" for "mänskliga rättigheter": MR is also the magnetic camera.
- "påta" alone (it also means to potter about); "intagen" (also: admitted to hospital).
- "förpassa", "förvisa", "arrestera": right in some senses, and for arrests abroad.
- "tillhör en av de främsta": the same words are right of a thing that belongs to someone.
- "allt för", "i fall", "i bland", "allt mer", "tvärt om": each has a sense written apart.
- "vare sig" for "varken", "före" and "innan", "man" and "folk", "dess" and "deras": need the sense.
- Numbers up to twelve in letters; names of holidays: the book says "normalt" and "i huvudsak".
- The abbreviations MS, CP, MC, PM, BH, EPA, IT in small letters: too often names.
- Dates such as "2021-08-04": the book shows "den 4 augusti 2021" as a model, not as a ban.
- "t.ex.": the book's sentence on expressions to write out does not name it; another book may.
- "vild strejk": the book calls "olovlig strejk" more correct and forbids nothing. A fault tagged "advice"?
- All-capital headlines, where the features on capitals misfire.

Features that mark a place and cannot say what to write instead: those that
`spraklint rules` shows without a `->` line. Some could say it with more code:

- `von_caps` where it opens a sentence: `rx` gives a replacement the capital of its hit.
- "1 kr" (krona), "25 %-ig" (25-procentig), "fel på datan" (datorn or datat).
- A direct quote cannot be seen: `skattereform`, `sa`, the swear words are right inside one.
- Two marks that overlap ("1.500 kr"): `corrected` makes the first replacement only.

Not read yet: TT's other pages, and the group's skill tt-text-judge (30 rules in its `rules.json`).

## translationese-swe (2026-11)

Rules not taken over:

- Means, not counts: words a sentence (`starter.sent_len`), the share of long words
  (`stats.long_words`), "av" after a noun made from a verb (`stats.av_nominal`, `stats.av_other`).
- Code, not regex: what stands first in a clause, and English word order
  (`wordorder.fronted_theme`, `subject_theme`, `v2_violation`).
- The parliament's own transcript habits: abbreviations written out, the dash, the
  exclamation mark (`connpunct.written_out_abbrev`, `parenthetical_dash`, `exclamation`).

## Other books of rules

- Svarta listan, Statsrådsberedningen, 4th edition, 2011: about 100 pairs "undvik / skriv hellre"
  ("föreligga" to "finnas"). It says of itself that it forbids nothing: faults tagged "advice".
- Snabba skrivregler, Isof, 2024: no apostrophe in a genitive; "9–13" or "mellan 9 och 13", not a
  mix; no semicolon for a colon. About 30 to 60 rules, mostly punctuation.
- Myndigheternas skrivregler, 8th edition, 2014: 41 pairs "skriv inte / skriv hellre" ("mottager"
  to "tar emot", "tillser" to "ser till"). Quote briefly; the book may not be copied.
- Redaktionella och språkliga frågor i EU-arbetet, 2017: "artikel 13 i EUF-fördraget", "ad hoc".
- LanguageTool's Swedish rules (LGPL-2.1): "allt mer" to "alltmer", "motto" for "måtto", about 30.
- Names with a date: "Kyjiv", "Odesa", "Donbas", "Tjornobyl" (Isof, 2026-09-21).
- Register from a dictionary: SAOL marks everyday words; editions 1 to 14 are open data. A way
  to tags "informal" and "formal" that rest on a source.

## English showing through (by the data: to be counted in two piles)

- Grankvist, thesis, Uppsala, 2016: "ta plats" (äga rum), "för en anledning" (av), "för exempel",
  "för en stund", "över tiden" (med tiden), "erkänna till", "är en läkare", "möta upp", "kollektion av".
- Lundberg, thesis, Halmstad, 2022: "när det kommer till", "forskning på", "fixerad på",
  "mer möjligheter" (fler), "uppdatering till".
- Nilsson, Linguistica Antverpiensia, 2002: "och som" (61 in original fiction, 100 in translated).
- Språktidningen on Katourgi's book, 2020: "Det låter som en plan", "Det gjorde min dag",
  "Jag är kall" (jag fryser), "stäng dina ögon" (blunda).
- A second pair of piles outside the parliament: the English-Swedish Parallel Corpus (ESPC).

## Written by a model (by the data: needs a pile of model text first)

- Piles: Riksdag text against two models (Zenodo record 20611280, 2026-06-12, CC BY 4.0);
  Welsh's thesis data, Uppsala, 2026 (abstracts and forum replies against GPT-5.2).
- Dashes for each 1000 sentences (Welsh; about 50 in Swedish news, Hadenius 2025-09-18).
- Phrases named without data, to count before believing: "Det handlar inte om X, utan om Y",
  "Det är viktigt att notera", "Sammanfattningsvis", "navigera landskapet" (Lindgren, 2026-04-27);
  "dock", "dessutom", "därmed", "i detta sammanhang", "avsevärt" (Ekengren Oscarsson, 2026-03-31).
- Verbs of emphasis, "betona", "understryka", "framhålla": overused in 24 of 34 languages, Swedish
  not among them (Juzek, arXiv 2605.25358, 2026-05-25).
- The patterns of humanize-multilingual (MIT, 2026-12): 66 regex rules in nine languages, none Swedish.
- Richness of vocabulary: the sign that held across 30 models (El Attar et al., arXiv 2606.04177).
- A sentence nobody can follow: a text about spraklint by a model (Claude Haiku, 2026-12-04) held
  "en sak var att leta efter; den hittar var den finns" and got no fault and a leaning of +0.4.
- An English word left as it is ("features", "featuren"), in a second such text, 2026-12-04.

## The tool itself

- A stamp of the rules on every result, so that scores of different rule sets are not compared.
- A leaning comes out about twice too large: features that fire together each count in full.
- 39 features by the data have fewer than 20 hits in the piles, 12 of them none: which way they lean rests on chance.
- An export of the book features as a Vale style, to mark text in an editor.
- More tags; a command that writes the corrected text.
