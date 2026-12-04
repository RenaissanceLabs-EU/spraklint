# spraklint

**Human review: none.**

Marks what is off in a Swedish text. Code where it can be, counts where it
must be; no model reads the text.

```
python3 -m spraklint check essay.txt      # the marks, a fault count, the leanings
python3 -m spraklint check texts.jsonl    # one JSON result for each line's "text"
python3 -m spraklint check essay.txt --skip advice   # leave out a tag, or the start of a name
python3 -m spraklint rules                # every feature as text
python3 -m unittest                       # the tests; they also run the examples below
```

What it is and how it works, in a text for it to read: written by a model
(Claude Haiku, 2026-12-04) and left as it came.

```python
>>> import spraklint
>>> text = (
...     "Spraklint är ett litet program som markerar vad som är fel i en svensk text. "
...     "Det används för att kolla datakvalitet, utvärdera vad språkmodeller skriver och kontrollera egen text. "
...     'Programmet är byggt av "features". '
...     "En feature är något man letar efter i texten, och den hittar alla ställen där det finns. "
...     "Ett ställe bedöms på två sätt. "
...     "Enligt boken, t.ex. TT:s stilbok, är det fel; felen räknas, och poängen är antal fel per 1000 ord. "
...     "Där boken också säger vad man ska skriva istället föreslår spraklint det. "
...     "Enligt datan räknas featuren i två högar, t.ex. översatt svenska och svenska skriven av svenskar. "
...     "Varje träff drar texten mot den hög där featuren är vanligare, och summan blir textens lutning. "
...     "Varje feature anger källan till sin regel. "
...     "Ingen språkmodell läser texten, det är kod och räkning."
... )
>>> print(spraklint.report(text, spraklint.check(text)))
1:476 sv.tt.write_apart  fault
  "istället" -> "i stället"
  Write these apart: "i dag", "i stället", "framför allt", "till sist", "över huvud taget".
<BLANKLINE>
1 fault in 134 words, 7 for each 1000
leans translated -2.6 (against native; 0 is balance)

```

The same from Python, on a sentence with more in it:

```python
>>> r = spraklint.check("Dessutom, vi vet att priset steg 25 % i går.")
>>> for m in r.marks:
...     print(m.text, "|", m.feature.name, "|", "fault" if m.feature.fault else "leans")
Dessutom, | sv.start.adverb_comma | leans
25 % | sv.tt.percent | fault
>>> r.score                              # faults for each 1000 words
111.11111111111111
>>> r.faults[0].replacement              # what the book would write, where the feature can say
'25 procent'
>>> spraklint.corrected("Idag steg priset 25 %.", spraklint.check("Idag steg priset 25 %.").marks)
'I dag steg priset 25 procent.'
>>> r.leaning["translated"] > 0          # above 0: more like translated text than native
True

```

What the words mean, and how a leaning is computed: the docstring of
`spraklint/__init__.py`. The features, each with the source of its rule:
`spraklint/sv.py`. How their rates were counted, and from which texts:
`spraklint/fit.py` and `spraklint/sv.json`.
