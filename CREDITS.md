# Credits, Data Sources, and Licenses

`spraklint`'s own source code is licensed under the **MIT License** (see [LICENSE](LICENSE)).

Bundled derivative data files and style-rule citations draw on the following open-access resources and published style guides. Every individual rule in `spraklint/data/*.json` also carries its own primary `source` field.

---

## 1. SALDO's Morphology (`spraklint/data/saldo.tsv`)

- **Resource:** SALDOs morfologi (`saldom.xml`, 128,036 lexical entries, 1,959,545 word forms)
- **Authors / Publisher:** Språkbanken Text, University of Gothenburg (Lars Borin, Markus Forsberg, Lennart Lönngren)
- **License:** Creative Commons Attribution 4.0 International (**CC BY 4.0**) — https://creativecommons.org/licenses/by/4.0/
- **DOI:** https://doi.org/10.23695/agcm-ny22
- **Resource page:** https://spraakbanken.gu.se/en/resources/saldom
- **Raw LMF XML:** https://svn.spraakbanken.gu.se/sb-arkiv/pub/lmf/saldom/saldom.xml
- **Derivative note:** `spraklint/data/saldo.tsv` is a plain-text, human-readable derivative lookup table (standalone word-form morphological tags, closed compounds, and `ci` compound-initial stems) compiled from `saldom.xml` using [`tools/build_saldo.py`](tools/build_saldo.py). To rebuild if upstream SALDO is updated:
  ```bash
  curl -fSL --compressed https://svn.spraakbanken.gu.se/sb-arkiv/pub/lmf/saldom/saldom.xml -o data_local/saldom.xml
  python3 tools/build_saldo.py data_local/saldom.xml --out spraklint/data/saldo.tsv
  ```

---

## 2. Nyordslistan / Isof Nyord (`spraklint/data/nyord.tsv`)

- **Resource:** Nyord (`isof-nyord.jsonl`, official Swedish new-word lists 1986–2025, 1,556 entries)
- **Authors / Publisher:** Institutet för språk och folkminnen (Isof) / Språkrådet (with Språktidningen), distributed by Språkbanken Text, University of Gothenburg
- **License:** Creative Commons Attribution 4.0 International (**CC BY 4.0**) — https://creativecommons.org/licenses/by/4.0/
- **DOI:** https://doi.org/10.23695/dqdn-zq31
- **Resource page:** https://spraakbanken.gu.se/resurser/nyord
- **Raw JSONL:** https://sprakbanken.se/nedladdningar/karp/isof-nyord.jsonl
- **Derivative note:** `spraklint/data/nyord.tsv` is a plain-text lookup table of single-word entries compiled from `isof-nyord.jsonl` using [`tools/build_nyord.py`](tools/build_nyord.py). To rebuild when a new annual list is published:
  ```bash
  curl -fSL https://sprakbanken.se/nedladdningar/karp/isof-nyord.jsonl -o data_local/isof-nyord.jsonl
  python3 tools/build_nyord.py data_local/isof-nyord.jsonl --out spraklint/data/nyord.tsv
  ```

---

## 3. Swedish Style Guides ("By the book" rules)

- **Språkrådet / Isof — Frågelådan** (`spraklint/data/sv_sr.json`, `spraklint/data/consistency.json`)
  - Publisher: Institutet för språk och folkminnen (Isof)
  - URL: https://frageladan.isof.se/
  - Each rule cites its specific FAQ entry ID and read date.
- **TT-språket** (`spraklint/data/sv_tt.json`)
  - Publisher: TT Nyhetsbyrån AB
  - URL: https://tt-spraket.tt.se/
  - House-style rules for newsroom Swedish (opt-in via `--book tt` / `books=("sr", "tt")`); each rule cites its exact page and read date.

---

## 4. Linguistic & Statistical References ("By the data" rules & Scope 2 metrics)

- **Translationese features & Europarl fitting (`spraklint/data/sv_data.json`, `spraklint/data/fitted.json`):**
  - Aijmer, K. (1996). *Swedish modal particles in a contrastive perspective.* Language Sciences 18(1–2): 393–427. doi:10.1016/0388-0001(96)00027-7
  - Aijmer, K. (2013, 2015, 2016). Studies on Swedish modal particles (*ju*, *väl*, *nog*).
  - Blum-Kulka, S. (1986). *Shifts of cohesion and coherence in translation.*
  - Danielsson, P. (2003). *Units of meaning in translation.* Translating and the Computer 25.
  - Fredriksson, A.-L. (2016). *A corpus-based contrastive study of the passive and related constructions in English and Swedish.* PhD thesis, University of Gothenburg.
  - Tirkkonen-Condit, S. (2004). *Unique items — over- or under-represented in translated language?* Benjamins. doi:10.1075/btl.48.14tir
  - Volansky, V., Ordan, N., & Wintner, S. (2015). *On the features of translationese.* Digital Scholarship in the Humanities 30(1): 98–118. doi:10.1093/llc/fqt031
  - Europarl parallel/monolingual parliamentary speeches (1997–2004) used to fit `translated` vs `native` rates.
- **Document readability & lexical diversity metrics (`spraklint/stats.py`):**
  - **LIX:** Björnsson, C.-H. (1968). *Läsbarhet.* Liber.
  - **OVIX:** Hultman, T. G., & Westman, M. (1977). *Gymnasistsvenska.* LiberLäromedel.
  - **MTLD:** McCarthy, P. M., & Jarvis, S. (2010). *MTLD, vocd-D, and HD-D: A validation study of sophisticated approaches to lexical diversity assessment.* Behavior Research Methods 42(2): 381–392.
