# språklint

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

```python
>>> import spraklint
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
