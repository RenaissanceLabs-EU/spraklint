"""The Swedish features.

Every feature names its `source`: the primary source of the rule, or, for a
rule we found ourselves, when and where.

By the book (`fault=True`): TT-språket, the writing rules of the news agency
TT. Each source quotes the sentence that makes a hit a fault; the quotes were
held against the pages on 2026-12-04.

By the data: features that lean a text toward "translated from English" or
away from it. Patterns and sources are taken over from translationese-swe
(tsw/rules, docs/literature.md), which marks each rule as found in the
literature or by its own counting in Europarl. That the four papers exist as
cited was checked on 2026-12-04 (Crossref, ACL Anthology); what each says is
as translationese-swe read it.
"""
import re

from . import Feature, rx

W = r"(?<![\w-])"  # the start of a word, not inside a hyphenated compound
E = r"(?![\w-])"  # the end of a word
START = r"(?:^|(?<=[.!?]\s))"  # the start of a sentence or of a line

TT_SIFFROR = "TT-språket, Siffror (tt-spraket.tt.se/siffror, read 2026-12-04): "
TT_FORKORTNINGAR = "TT-språket, Förkortningar (tt-spraket.tt.se/forkortningar, read 2026-12-04): "

AIJMER = (
    'Aijmer (1996), "Swedish modal particles in a contrastive perspective", '
    "Language Sciences 18(1-2): 393-427, doi:10.1016/0388-0001(96)00027-7"
)
UNIQUE_ITEMS = (
    'Tirkkonen-Condit (2004), "Unique items — over- or under-represented in translated language?", '
    "in Mauranen & Kujamäki (eds.), Translation Universals: Do They Exist?, Benjamins, 177-184, "
    "doi:10.1075/btl.48.14tir"
)
DANIELSSON = (
    'Danielsson (2003), "Units of meaning in translation - how to make real use of corpus evidence", '
    "Translating and the Computer 25, aclanthology.org/2003.tc-1.11"
)
VOLANSKY = (
    'Volansky, Ordan & Wintner (2015), "On the features of translationese", '
    "Digital Scholarship in the Humanities 30(1): 98-118, doi:10.1093/llc/fqt031"
)
# Ours: found in translationese-swe on 2026-11-05 by counting in the Europarl
# speeches of 1997 to 2004, translated against native. The rule is named in brackets.
OURS = "Ours, found in translationese-swe on 2026-11-05 by counting in Europarl speeches"

ADVERB = (
    r"(?:dessutom|därför|vidare|slutligen|emellertid|dock|således|alltså|följaktligen|därmed|först|"
    r"sedan|nu|då|tyvärr|lyckligtvis|naturligtvis|givetvis|självklart|faktiskt|kanske|samtidigt|"
    r"sammanfattningsvis|avslutningsvis|för\s+det\s+första|för\s+det\s+andra|med\s+andra\s+ord|"
    r"i\s+själva\s+verket|å\s+ena\s+sidan|å\s+andra\s+sidan|trots\s+detta|i\s+synnerhet|framför\s+allt)"
)

FEATURES = [
    # ---------------------------------------------------------------- by the book
    Feature(
        "sv.tt.percent",
        rx(r"\d+(?:,\d+)?\s?%"),
        'Write out "procent" instead of the sign %.',
        "Priset steg 25 % i går.",
        TT_SIFFROR + '"TT använder inte tecknet % och vanligen inte heller förkortningen proc '
        'utan skriver ut ordet procent."',
        fault=True,
    ),
    Feature(
        "sv.tt.clock",
        # only after "klockan" or "kl": a bare 3:16 is as often a verse, a scale or a race time
        rx(W + r"(?:klockan|kl\.?)\s?(?:[01]?\d|2[0-3]):[0-5]\d(?![\d:])"),
        'A clock time takes a point, not a colon: "klockan 18.30".',
        "Mötet börjar klockan 18:30.",
        TT_SIFFROR + '"Vi använder punkt för att skilja timmar och minuter åt"',
        fault=True,
    ),
    Feature(
        "sv.tt.thousands",
        rx(r"(?<![\d.,])[1-9]\d{0,2}(?:\.\d{3})+(?!\d|[.,]\d)"),
        'Thousands are set apart by a space, not a point: "1 609 000".',
        "Det kom 1.000 personer.",
        TT_SIFFROR + '"Ingen punkt sätts ut för att markera tusental eller därutöver: 1 609 000."',
        fault=True,
    ),
    Feature(
        "sv.tt.abbrev",
        # "ca" only before a number: "Ca" is also calcium
        rx(
            r"(?<![\w/-])(?:(?:bl\.\s?a\.?|bl\sa|m\.\s?fl\.?|m\sfl|d\.\s?v\.\s?s\.?|dvs\.?|etc\.?|m\.\s?m\.|"
            r"o\.\s?s\.\s?v\.?|osv\.?|o\.\s?d(?:yl)?\.)(?!\w)|ca\.?(?=\s\d))"
        ),
        'Write the expression out: "bland annat", "cirka", "det vill säga", "och så vidare".',
        "Det gäller bl.a. skatter, dvs. ca 50 kronor.",
        TT_FORKORTNINGAR + '"I TT:s texter skriver vi ut uttrycken bland annat, bland andra, cirka, '
        'med flera, det vill säga, etcetera, med mera, och dylikt och så vidare."',
        fault=True,
    ),
    # ---------------------------------------------------------------- by the data
    Feature(
        "sv.calque.faktum",
        rx(W + r"(?:det\s+faktum|faktumet)\s+att" + E),
        'Word for word from English "the fact that"; Swedish needs only "att".',
        "Vi är missnöjda med det faktum att siffrorna har gömts.",
        OURS + " (calques.lexicon): a candidate by judgement, kept because it leans.",
    ),
    Feature(
        "sv.calque.forst_av_allt",
        rx(W + r"först\s+av\s+allt" + E),
        'Word for word from English "first of all"; Swedish says "först och främst".',
        "Först av allt vill jag tacka er.",
        OURS + " (calques.lexicon): a candidate by judgement, kept because it leans.",
    ),
    Feature(
        "sv.calque.spendera",
        rx(W + r"spender(?:a|ar|ade|at|as|ades)" + E),
        'From English "spend"; Swedish says "lägga pengar på", "använda", "tillbringa".',
        "Vi spenderar för mycket pengar.",
        OURS + " (calques.lexicon): a candidate by judgement, kept because it leans.",
    ),
    Feature(
        "sv.calque.skulle_vilja",
        rx(W + r"(?:jag|vi)\s+skulle\s+(?:vilja|önska)" + E + "|" + W + r"skulle\s+(?:jag|vi)\s+(?:vilja|önska)" + E),
        'From English "I would like to"; Swedish says "jag vill".',
        "Jag skulle vilja tacka föredraganden.",
        OURS + " (register.skulle_vilja_vs_vill): a candidate by judgement, kept because it leans.",
    ),
    Feature(
        "sv.future.kommer_att",
        rx(
            W + r"kommer\s+(?:(?:inte|också|även|nog|säkert|sannolikt|förmodligen|troligen|troligtvis|"
            r"alltid|aldrig|därför|då|nu|snart|därmed|dessutom|jag|vi|ni|de|det|den|detta|man|han|hon)"
            r"\s+)?att" + E
        ),
        'Future with "kommer att", where English has "will"; for what is intended Swedish says "ska".',
        "Kommissionen kommer att agera.",
        OURS + " (register.kommer_att_vs_ska).",
    ),
    Feature(
        "sv.future.ska",
        rx(W + r"(?:ska|skall)" + E),
        'Future and intention with "ska" or "skall", the Swedish default.',
        "Vi ska rösta i morgon.",
        OURS + " (register.kommer_att_vs_ska). It turns around a finding of " + DANIELSSON + ', where "skall" is '
        'a keyword of translated Swedish and "ska" of original: counted together, both lean native.',
    ),
    Feature(
        "sv.particle.ju",
        rx(W + r"ju" + E + r"(?!\s+(?:\w+(?:re|are)|mer|mera|fler|flera|förr|mest)\b)"),
        'The particle "ju" (as we both know). English has no word that calls for it.',
        "Det vet vi ju alla.",
        AIJMER + "; " + UNIQUE_ITEMS,
    ),
    Feature(
        "sv.particle.namligen",
        rx(W + r"(?<![,:;–(\-]\s)(?<![,:;–(\-])nämligen" + E),
        'Explaining "nämligen" inside a clause. English has no word that calls for it.',
        "Jag anser nämligen att det är fel.",
        OURS + " (particles.namligen), led by the hypothesis of " + UNIQUE_ITEMS,
    ),
    Feature(
        "sv.particle.anda",
        rx(W + r"ändå" + E),
        'The particle "ändå" (all the same).',
        "Vi röstar ändå för förslaget.",
        OURS + " (particles.anda), led by the hypothesis of " + UNIQUE_ITEMS,
    ),
    Feature(
        "sv.pronoun.man",
        rx(W + r"(?<!en )(?<!den )man" + E + r"(?!\s+och\s+kvinn)"),
        'The pronoun "man" for people in general, where English has "you", "we", "one" or a passive.',
        "Så kan man inte göra.",
        OURS + " (particles.generic_man), led by the hypothesis of " + UNIQUE_ITEMS,
    ),
    Feature(
        "sv.verb.tycka",
        rx(W + r"tyck(?:er|te|a|t)" + E),
        'The everyday verb "tycka" for an opinion, where a translation takes "anse".',
        "Jag tycker att det är bra.",
        DANIELSSON + ', where "tycker att det här" is typical of original Swedish; widened to the verb in '
        "translationese-swe on 2026-11-05 (register.tycker_vs_anser).",
    ),
    Feature(
        "sv.start.och",
        rx(START + r"Och" + E, re.MULTILINE),
        'A sentence that opens with "Och", as English opens with "And".',
        "Vi röstade. Och sedan gick vi hem.",
        "The kind of feature, the first word of a sentence, is from " + VOLANSKY + ". This word: "
        + OURS + " (connpunct.initial_och).",
    ),
    Feature(
        "sv.start.men",
        rx(START + r"Men" + E, re.MULTILINE),
        'A sentence that opens with "Men", as English opens with "But".',
        "Vi röstade. Men det hjälpte inte.",
        "The kind of feature, the first word of a sentence, is from " + VOLANSKY + ', who find "But" more '
        "often at the start in original English. This word, leaning the other way: " + OURS
        + " (connpunct.initial_men).",
    ),
    Feature(
        "sv.start.adverb_comma",
        rx(START + ADVERB + r"\s*,", re.IGNORECASE | re.MULTILINE),
        "A comma after an opening adverb, as in English; Swedish goes straight on to the verb.",
        "Dessutom, vi måste se till att detta genomförs.",
        OURS + " (connpunct.initial_adverbial_comma).",
    ),
]
