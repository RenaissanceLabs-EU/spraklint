# språklint

Fast, zero-dependency Swedish text linter. Pure Python stdlib; no ML models.

## Install

Requires Python 3.9+.

```bash
pip install .
```

## What it checks

All declarative rules compile into a single-pass token index and literal prefilter with exact regex parity.

| Layer | Rules | Default | What it catches |
|---|---|---|---|
| **Språkrådet (`sr`)** | 32 | on | General Swedish faults (*Frågelådan*), with suggested replacements |
| **TT-språket (`tt`)** | 86 | opt-in (`--book tt`) | Newsroom house style (`--book all` enables `sr` + `tt`) |
| **Consistency** | 5 | on | Mixed variants in one document (`idag`/`i dag`, `sa`/`sade`, `ska`/`skall`, …) |
| **Translationese** | 129 | on | Corpus-fitted markers scoring `leaning["translated"]` vs. native Swedish |
| **Document stats** | — | on | `LIX`, `OVIX`, `MTLD`, mean lengths, punctuation rates, repeated openers |
| **SALDO lexicon** | 3 + OOV | opt-in (`--saldo`) | Split compounds (*särskrivning*), unambiguous `en`/`ett` gender, `att` + finite verb, compound-aware OOV rate |

Quote-sensitive rules are skipped inside direct quotes by default (`--no-quotes` / `skip_quotes=False`). Filter rules with `--only` / `--skip` by name prefix, book, or tag (e.g. `advice`).

## CLI

```bash
# Check stdin, a file, or a directory recursively (.txt, .md, .rst)
spraklint check essay.txt
spraklint check docs/ --book all --skip advice
spraklint check essay.txt --saldo --show-stats
spraklint check essay.txt --json

# Stream JSONL in parallel (expects a "text" field per line)
cat corpus.jsonl | spraklint check --jsonl --workers 8 | jq -c 'select(.score == 0)'

# Apply suggested fixes (experimental — can be triggered by false positives)
spraklint fix < essay.txt > clean.txt
spraklint fix docs/ --book all --in-place

# Print active rules with examples and sources (human- or LLM-ready)
spraklint rules --book sr --skip advice
```

Exit codes: `0` clean · `1` faults found · `2` error.

> **Experimental:** Auto-fix (`spraklint fix` / `spraklint.fix`) can be triggered by false positives. Review diffs rather than running `--in-place` blindly.

## Python API

```python
import spraklint
from spraklint import Linter

# One-liners (default: Språkrådet general Swedish, books=("sr",))
r = spraklint.check("Vi satsar på högre kvalite.")
r.faults          # [Mark(text='kvalite', replacement='kvalitet', ...)]
r.score           # 200.0 (faults per 1,000 words)
r.leaning         # {'translated': ...}
r.stats           # Stats(words=5, lix=25.0, ovix=..., mtld=..., ...)

# Experimental auto-fix (may trigger on false positives)
spraklint.fix("Idag steg priset 25 %.", books=("sr", "tt"))
# 'I dag steg priset 25 procent.'

# Optional static SALDO + Nyordslistan lexicon
r = spraklint.check("Han lämnade bilen på en bil verkstad.", lexicon=True)
r.stats.oov_rate  # 0.0

# Pre-compiled reusable linter (for batch pipelines & RL judges)
linter = Linter(books=("sr",), skip=("advice",), skip_quotes=True, stats=True)
for res in linter.check_iter(texts, workers=4):
    ...
for path, res in linter.check_path("docs/"):
    ...
```

## Versioning

`spraklint` follows [Semantic Versioning](https://semver.org/) (`MAJOR.MINOR.PATCH`), tracked in [pyproject.toml](pyproject.toml) (currently `0.2.0`):

- **MAJOR** — breaking CLI or Python API changes, or changes to default books, scoring, or rule IDs that break score comparability across runs.
- **MINOR** — backwards-compatible additions (new rules, opt-in books, lexicon updates, metrics, CLI flags).
- **PATCH** — bug fixes, false-positive fixes, replacement corrections, and documentation updates.

While on `0.x.y`, minor versions may include breaking changes until `1.0.0` stabilizes the API and rule set.

## Development

```bash
python3 -m unittest discover -s tests
```

Rebuild scripts for bundled SALDO (`tools/build_saldo.py`) and Isof Nyordslistan (`tools/build_nyord.py`) tables are documented in [CREDITS.md](CREDITS.md).

## License & Credits

Source code is MIT-licensed ([LICENSE](LICENSE)). External data sources and style-guide citations (SALDO CC BY 4.0, Isof Nyordslistan CC BY 4.0, Språkrådet, TT-språket, and academic references) are listed in [CREDITS.md](CREDITS.md).
