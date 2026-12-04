"""The Swedish features.

Every feature names its `source`: the primary source of the rule, or, for a
rule we found ourselves, when and where.

By the book (`fault=True`): TT-språket, the writing rules of the news agency
TT. Each source quotes the sentence that makes a hit a fault; the quotes were
held against the pages on 2026-12-04.

By the data: features that lean a text toward "translated from English" or
away from it. Patterns and sources are taken over from translationese-swe
(tsw/rules, docs/literature.md), which marks each rule as found in the
literature or by its own counting in Europarl. That the works exist as
cited was checked on 2026-12-04 (Crossref, ACL Anthology, publishers' lists);
what each says is as translationese-swe read it.
"""
import re

from . import Feature, rx

# The bounds of a word, for where one stands at an end of a pattern. Inside a pattern
# (after another lookbehind, or in one branch of a choice) the same two are written out.
W = r"(?<![\w-])"  # the start of a word, not inside a hyphenated compound
E = r"(?![\w-])"  # the end of a word
START = r"(?:^|(?<=[.!?]\s))"  # the start of a sentence or of a line
# mid-sentence: after a small letter or a comma. Only where case counts (flags 0).
MID = r"(?<=[a-zåäö,] )"
# a count before a plural: a number or a word for one
COUNT = (
    r"(?:\d[\d\s,]*(?:\s(?:tusen|miljoner|miljarder))?|flera|många|några|alla|fler|färre|"
    r"tusentals|hundratals|två|tre|fyra|fem|sex|sju|åtta|nio|tio|elva|tolv)"
)

TT_SIFFROR = "TT-språket, Siffror (tt-spraket.tt.se/siffror, read 2026-12-04): "
TT_FORKORTNINGAR = "TT-språket, Förkortningar (tt-spraket.tt.se/forkortningar, read 2026-12-04): "
TT_ORDFORMER = "TT-språket, Ordformer (tt-spraket.tt.se/ordformer, read 2026-12-04): "
TT_ALLMANNA = "TT-språket, Allmänna skrivregler (tt-spraket.tt.se/allmanna-skrivregler, read 2026-12-04): "
TT_SAMMANSKRIVNING = (
    "TT-språket, Sammanskrivning och särskrivning "
    "(tt-spraket.tt.se/sammanskrivning-och-sarskrivning, read 2026-12-04): "
)
TT_VERSALER = "TT-språket, Versalt eller gement (tt-spraket.tt.se/versaler-och-gemener, read 2026-12-04): "
TT_VALJ = "TT-språket, Välj rätt ord (tt-spraket.tt.se/valj-ratt-ord, read 2026-12-04): "
TT_NAMN = "TT-språket, Namn och titlar (tt-spraket.tt.se/namn-och-titlar, read 2026-12-04): "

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
AIJMER_2015 = (
    'Aijmer (2015), "The Swedish modal particle väl in a contrastive perspective", '
    "Nordic Journal of English Studies 14(1), doi:10.35360/njes.344"
)
AIJMER_2016 = (
    'Aijmer (2016), "The Swedish modal particle nog. A contrastive analysis", '
    "Nordic Journal of English Studies 15(3): 149-170, doi:10.35360/njes.379"
)
AIJMER_2013 = (
    'Aijmer (2013), "Analyzing modal adverbs as modal particles and discourse markers", '
    "in Discourse Markers and Modal Particles (Pragmatics & Beyond New Series 234), Benjamins, 89-106, "
    "doi:10.1075/pbns.234.04aij"
)
FREDRIKSSON = (
    'Fredriksson (2016), "A corpus-based contrastive study of the passive and related constructions '
    'in English and Swedish", PhD thesis, University of Gothenburg'
)
BLUM_KULKA = (
    'Blum-Kulka (1986), "Shifts of cohesion and coherence in translation", '
    "in House & Blum-Kulka (eds.), Interlingual and Intercultural Communication, Narr, 17-35"
)
# Ours: found in translationese-swe on 2026-11-05 by counting in the Europarl
# speeches of 1997 to 2004, translated against native. The rule is named in brackets.
OURS = "Ours, found in translationese-swe on 2026-11-05 by counting in Europarl speeches"
OURS_06 = OURS.replace("2026-11-05", "2026-11-06")  # those added a day later
PARTICLE = (
    AIJMER + ', where "ju", "nog", "väl" and "visst" have no stable English match. That a translation '
    "then has fewer of them is the hypothesis of " + UNIQUE_ITEMS + "."
)
OF_COURSE = (
    OURS + " (particles.of_course). " + AIJMER_2013 + ' notes that English "of course" has uses like the '
    'particle "ju"; that it is then translated "naturligtvis" or "givetvis" is how translationese-swe read it.'
)
# The list of calques in translationese-swe: phrases its author judged to be word for word from English.
CALQUE = OURS + " (calques.lexicon): a candidate by judgement, kept because it leans."
CALQUE_06 = (
    "Ours, added to translationese-swe on 2026-11-06 by judgement (calques.lexicon): "
    "too rare in the Europarl speeches to count."
)
CONNECTIVE = (
    "The kind of feature, cohesive markers, is from " + VOLANSKY + ". This phrase: " + OURS
    + " (connpunct.calque_connectives)."
)

# Tags: free labels on a feature, each said once here. They say what a feature is about,
# never how it is judged. --only and --skip take them.
TAGS = {
    "advice": 'The book words it as advice ("undvik", "bör", "att föredra"), not as a ban.',
}

# ---- what to write instead: the tables the replacements of the book features look in
LAST_POINT = r"(?:\.(?!\s+[A-ZÅÄÖ]|\s*$))?"  # a point after an abbreviation, unless it also ends the sentence
WRITTEN_OUT = {
    "bla": "bland annat", "mfl": "med flera", "dvs": "det vill säga", "etc": "etcetera", "mm": "med mera",
    "osv": "och så vidare", "od": "och dylikt", "odyl": "och dylikt", "ca": "cirka",
    "mkr": "miljoner kronor", "mdr": "miljarder", "milj": "miljoner", "proc": "procent", "kr": "kronor",
}
PLURAL = {
    "dollars": "dollar", "euros": "euro", "oscars": "Oscar", "containers": "containrar", "studios": "studior",
    "videos": "videor",
}
SKATTEREFORM = {
    "skattereform": "skatteomläggning", "skattereformen": "skatteomläggningen",
    "skattereformer": "skatteomläggningar", "skattereformerna": "skatteomläggningarna",
}
SWEAR = {"f-n": "fan", "j-la": "jävla", "j-lar": "jävlar", "j-vlar": "jävlar", "djeflar": "jävlar"}
# only the names the book itself normalises; for the others the feature says nothing
NORMALISED = {
    "iPhone": "Iphone", "GöteborgsOperan": "Göteborgsoperan", "SpaceX": "Space X", "AstraZeneca": "Astra Zeneca",
}
# TT-språket's list "Skriv isär": the word as it is wrongly joined, and as the book writes it
APART = {
    "idag": "i dag", "igår": "i går", "igång": "i gång", "ikapp": "i kapp", "ikraft": "i kraft", "ifred": "i fred",
    "ifråga": "i fråga", "istånd": "i stånd", "istället": "i stället", "isänder": "i sänder", "alltfler": "allt fler",
    "efterhand": "efter hand", "framförallt": "framför allt", "fördenskull": "för den skull",
    "förövrigt": "för övrigt", "fördetta": "före detta", "nuförtiden": "nu för tiden",
    "någotsånär": "något så när", "omintet": "om intet", "rentav": "rent av", "runtomkring": "runt omkring",
    "runtom": "runt om", "tillsist": "till sist", "tillsvidare": "tills vidare", "tillvara": "till vara",
    "tillgodo": "till godo", "tillfreds": "till freds", "tilldess": "till dess", "tillhands": "till hands",
    "tillkänna": "till känna", "tillmötes": "till mötes", "tillpass": "till pass", "tillreds": "till reds",
    "tillsynes": "till synes", "tillspillo": "till spillo", "tillväga": "till väga", "tillövers": "till övers",
    "underhand": "under hand", "undertiden": "under tiden", "varsin": "var sin",
    "överhuvudtaget": "över huvud taget", "överhövan": "över hövan", "överlag": "över lag",
    "överstyr": "över styr", "överända": "över ända",
}


def small(m):
    """A replacement: the hit in small letters."""
    return m.group().lower()


def small_first(m):
    """A replacement: the hit with a small first letter."""
    return m.group()[:1].lower() + m.group()[1:]


FEATURES = [
    # ---------------------------------------------------------------- by the book
    Feature(
        "sv.tt.percent",
        # "25 %-ig" is marked too, but there the word is another ("25-procentig"): nothing to say
        rx(r"(\d+(?:,\d+)?)\s?%", replace=lambda m: None if m.string.startswith("-", m.end()) else m.group(1) + " procent"),
        'Write out "procent" instead of the sign %.',
        "Priset steg 25 % i går.",
        TT_SIFFROR + '"TT använder inte tecknet % och vanligen inte heller förkortningen proc '
        'utan skriver ut ordet procent."',
        fault=True,
    ),
    Feature(
        "sv.tt.clock",
        # only after "klockan" or "kl": a bare 3:16 is as often a verse, a scale or a race time
        rx(W + r"((?:klockan|kl\.?)\s?(?:[01]?\d|2[0-3])):([0-5]\d)(?![\d:])", replace=r"\1.\2"),
        'A clock time takes a point, not a colon: "klockan 18.30".',
        "Mötet börjar klockan 18:30.",
        TT_SIFFROR + '"Vi använder punkt för att skilja timmar och minuter åt"',
        fault=True,
    ),
    Feature(
        "sv.tt.thousands",
        rx(r"(?<![\d.,])[1-9]\d{0,2}(?:\.\d{3})+(?!\d|[.,]\d)", replace=lambda m: m.group().replace(".", " ")),
        'Thousands are set apart by a space, not a point: "1 609 000".',
        "Det kom 1.000 personer.",
        TT_SIFFROR + '"Ingen punkt sätts ut för att markera tusental eller därutöver: 1 609 000."',
        fault=True,
    ),
    Feature(
        "sv.tt.abbrev",
        # "ca" only before a number: "Ca" is also calcium. Those that end a list ("osv.") leave
        # their last point outside the hit where it also ends the sentence.
        rx(
            r"(?<![\w/-])(?:(?:bl\.\s?a\.?|bl\sa|d\.\s?v\.\s?s\.?|dvs\.?|(?:m\.\s?fl|m\sfl|etc|m\.\s?m|"
            r"o\.\s?s\.\s?v|osv|o\.\s?d(?:yl)?)" + LAST_POINT + r")(?!\w)|ca\.?(?=\s\d))",
            replace=lambda m: WRITTEN_OUT[re.sub(r"[^a-zåäö]", "", m.group().lower())],
        ),
        'Write the expression out: "bland annat", "cirka", "det vill säga", "och så vidare".',
        "Det gäller bl.a. skatter, dvs. ca 50 kronor.",
        TT_FORKORTNINGAR + '"I TT:s texter skriver vi ut uttrycken bland annat, bland andra, cirka, '
        'med flera, det vill säga, etcetera, med mera, och dylikt och så vidare."',
        fault=True,
    ),
    # ---------------------------------------------------------------- Siffror
    Feature(
        "sv.tt.nr",
        rx(W + r"nr\.?\s?(\d+)", replace=r"nummer \1"),
        'Write "nummer" instead of the abbreviation "nr".',
        "Han bor i rum nr 28.",
        TT_SIFFROR + '"Notera att TT inte använder förkortningen nr."',
        fault=True,
    ),
    Feature(
        "sv.tt.money_abbrev",
        # only after a number: "kr" or "milj" alone may be a name or a quoted abbreviation
        rx(
            r"(\d+(?:[ ,.]\d+)*)\s?(mkr|mdr|milj|proc|kr)(?!\w)",
            # "1 kr" is "1 krona", not "1 kronor": nothing to say
            replace=lambda m: None if m.group(1) == "1" else m.group(1) + " " + WRITTEN_OUT[m.group(2).lower()],
        ),
        'Write out "miljoner", "miljarder", "procent" and "kronor".',
        "Vinsten blev 3,6 mkr och priset 25 kr.",
        TT_SIFFROR + '"TT använder inte förkortningarna mkr, mdr, milj, proc och kr."',
        fault=True,
    ),
    Feature(
        "sv.tt.precise_tiden",
        rx(r"(?<![\d.])((?:[01]?\d|2[0-3])\.[0-5]\d)-tiden", replace=r"\1"),
        'A precise time takes no "-tiden": write "vid 18.30" or "strax före klockan 19".',
        "Larmet kom vid 18.30-tiden.",
        TT_SIFFROR + '"Skriv inte 18.30-tiden, eftersom slutledet ”-tiden” är ett vidare uttryck '
        'som mer lämpar sig för hela timmar."',
        fault=True,
    ),
    Feature(
        "sv.tt.odd_tal",
        # a number that does not end in 0: "25-tal"; decades such as "1980-talet" end in 0
        rx(W + r"\d*[1-9]-tal(?:et|s)?" + E),
        '"-tal" goes only with even tens: write "ett 20-tal", not "ett 25-tal".',
        "Det kom ett 25-tal personer.",
        TT_SIFFROR + '"Skriv: ett 20-tal, ett 30-tal, men inte 25-tal." "Uttrycket -tal används vid jämna tiotal."',
        fault=True,
    ),
    Feature(
        "sv.tt.tredjedels",
        rx(W + r"två\s+tredjedels" + E, replace="två tredjedelars"),
        'Write "två tredjedelars majoritet", not "två tredjedels".',
        "Förslaget fick två tredjedels majoritet.",
        TT_SIFFROR + '"Det heter två tredjedelars majoritet, inte två tredjedels."',
        fault=True,
    ),
    Feature(
        "sv.tt.i_tiotusentals",
        # only before a stop: "i tiotusentals år" (for tens of thousands of years) is correct
        rx(W + r"i\s+(?:tio|hundra)?tusentals(?=\s*(?:[.,;:!?)]|$))", replace=lambda m: m.group()[:-1]),
        'Write "i tiotusental" or "tiotusentals", not "i tiotusentals".',
        "De demonstrerade i tiotusentals.",
        TT_SIFFROR + '"Det heter tiotusentals eller i tiotusental, men inte i tiotusentals."',
        fault=True,
    ),
    # ---------------------------------------------------------------- Förkortningar
    Feature(
        "sv.tt.ngo",
        rx(W + r"NGO(?![a-zåäöA-ZÅÄÖ])", 0),
        'Write "enskilda organisationer" or "icke-statliga organisationer", not "NGO".',
        "Flera NGO:er kritiserade beslutet.",
        TT_VALJ + '"TT använder inte förkortningarna NGO och MR."',
        fault=True,
    ),
    Feature(
        "sv.tt.e_road_definite",
        rx(W + r"(E\d{1,2}):an" + E, 0, replace=r"\1"),
        'A European road takes no definite form: write "E6", not "E6:an".',
        "Olyckan skedde på E6:an i går.",
        TT_FORKORTNINGAR + '"Undvik bestämd form på Europavägar (skriv E6 och inte E6:an)."',
        fault=True,
        tags=("advice",),
    ),
    Feature(
        "sv.tt.lower_words",
        # "TV4" is a name: no letter or digit may follow; "MC", "PM", "BH", "EPA" left out
        # (a rapper's MC, the time PM, Bosnia's BH, the US agency EPA)
        rx(W + r"(?:TV|VD|DNA|SMS|UFO|PVC|VVS|CD|PC|ID|OB(?=-)|PR(?=-)|PET(?=-)|ROT(?=-))(?!\w)", 0, replace=small),
        'These abbreviations have become words and are written in lower case: "tv", "vd", "dna", "sms".',
        "Bolagets VD syntes på TV:n.",
        TT_FORKORTNINGAR + '"En del förkortningar har med tiden blivit självständiga ord i svenskan och dessa '
        'skriver vi gement: bh eller behå, cd, dna, epa-traktor, id-kort, laser, mc, ob-tillägg, pet-flaska, '
        'pc, pm, pr, pvc, radar, rot-avdrag, sms, tv, ufo, vd, vvs."',
        fault=True,
    ),
    Feature(
        "sv.tt.lower_medical",
        # "MS" and "CP" left out: "MS Estonia" is a ship, and both are common initials;
        # before a capital it is part of a name ("HIV-Sverige")
        rx(W + r"(?:ADHD|DAMP|AIDS|HIV|SARS|TBC|EHEC)(?!\w|-[A-ZÅÄÖ])", 0, replace=small),
        'Write medical terms in lower case: "adhd", "aids", "hiv", "sars", "tbc".',
        "Hon fick diagnosen ADHD och han har HIV.",
        TT_FORKORTNINGAR + '"Samma sak gäller medicinska begrepp som adhd, damp, aids, hiv, sars, cp, ms, '
        'tbc och ehec."',
        fault=True,
    ),
    Feature(
        "sv.tt.lower_tech",
        rx(W + r"(?:ADSL|DVD|GPS|GPRS|MMS|MP3|URL|VHS|DAB(?=-)|QR(?=-)|SIM(?=-))(?!\w)", 0, replace=small),
        'Write technical terms in lower case: "dvd", "gps", "mms", "qr-kod", "sim-kort".',
        "Han köpte en DVD och ett nytt SIM-kort.",
        TT_FORKORTNINGAR + '"I några fall är små bokstäver att föredra därför att besläktade ord brukar skrivas '
        'gement."',
        fault=True,
        tags=("advice",),
    ),
    Feature(
        "sv.tt.lower_covid",
        rx(W + r"(?:COVID|" + MID + r"Covid)(?![a-zA-Z])", 0, replace=small),
        'Write "covid-19" in lower case.',
        "Han insjuknade i COVID-19 i mars.",
        TT_VERSALER + '"Andra sjukdomar, tillstånd och smittoämnen som oftast betecknas med förkortningar '
        'skrivs med gemener: damp, covid-19 och adhd i enlighet med tbc, aids och hiv."',
        fault=True,
    ),
    Feature(
        "sv.tt.word_abbrev_caps",
        rx(W + r"(?:NATO|IKEA|SIDA|JAS|SAAB|NASA|FIFA|UEFA|UNICEF|UNESCO|OPEC|SÄPO)(?::s)?(?![a-zA-ZåäöÅÄÖ])", 0, replace=lambda m: m.group().capitalize().replace(":", "")),
        'An abbreviation said as a word takes one capital: "Nato", "Ikea", "Sida", "Jas".',
        "Sverige söker medlemskap i NATO.",
        TT_FORKORTNINGAR + '"Namnförkortningar på företag, organisationer och dylikt som uttalas som ord skrivs '
        'med versal begynnelsebokstav: Ikea, Aga, Jas, Nato, Sida."',
        fault=True,
    ),
    Feature(
        "sv.tt.word_abbrev_colon",
        rx(W + r"[A-ZÅÄÖ][a-zåäö]{2,}:s(?!\w)", 0, replace=lambda m: m.group().replace(":", "")),
        'A name said as a word takes its genitive without a colon: "Natos", "Sidas".',
        "Det är Nato:s största övning.",
        TT_FORKORTNINGAR + '"Till förkortningar som uttalas som ord fogas genitivändelsen utan kolon: Natos, Sidas."',
        fault=True,
    ),
    Feature(
        "sv.tt.mbl_verb",
        rx(W + r"mbl:a((?:r|de|t|s)?)" + E, replace=r"mbl-förhandla\1"),
        'Write "mbl-förhandla", not the verb "mbl:a".',
        "Facket vill mbl:a frågan.",
        TT_FORKORTNINGAR + '"Även ”att mbl:a” förekommer, men eftersom det kan vara svårare att uppfatta '
        'verbformen undviker vi den."',
        fault=True,
        tags=("advice",),
    ),
    # ---------------------------------------------------------------- Ordformer
    Feature(
        "sv.tt.skall",
        # "skall" is also a noun, a dog's bark ("ett högt skall"): hit only after a subject
        # or before a word that only the verb can take
        rx(
            r"(?:(?<=\bjag\s)|(?<=\bdu\s)|(?<=\bhan\s)|(?<=\bhon\s)|(?<=\bvi\s)|(?<=\bni\s)|(?<=\bde\s)|"
            r"(?<=\bman\s)|(?<=\bsom\s)|(?<=\bdet\s)|(?<=\bvad\s)|(?<=\bhur\s))skall" + E
            + r"|" + W + r"skall(?=\s+(?:inte|ej|vi|jag|du|han|hon|ni|de|det|man|också|nu|ha|vara|bli|kunna|"
            r"göra|ske|gälla|få|ta|ge)\b)",
            replace="ska",
        ),
        'Write "ska", not "skall".',
        "Regeringen skall inte ändra lagen.",
        TT_ORDFORMER + '"TT använder formerna sade och ska."',
        fault=True,
    ),
    Feature(
        "sv.tt.sa",
        # lower case, or "Sa" opening a sentence; "SA" and a "Sa" inside a sentence are names
        rx(r"(?:" + START + r"Sa|" + W + r"sa)" + E, re.MULTILINE, replace="sade"),
        'Write "sade", not "sa".',
        "Det är svårt, sa han.",
        TT_ORDFORMER + '"TT använder formerna sade och ska."',
        fault=True,
    ),
    Feature(
        "sv.tt.fixed_particle_verb",
        # finite forms only: "uttag" and "mottagare" are nouns, "påta" alone is to potter about
        rx(
            W + r"(?:(?:ut|mot)(?:ta|tar|tas|tog|togs|tagit|tagits)|påtog|påtogs|påtagit|påtagits|"
            r"påtar?\s+sig)" + E
        ),
        'Write the loose form: "ta ut", "ta på sig", "ta emot".',
        "Hon mottog priset i går.",
        TT_ORDFORMER + '"Undvik osköna och tvetydiga former av typen utta, påta, motta." '
        '"Skriv i stället ta ut, ta på, ta emot."',
        fault=True,
        tags=("advice",),
    ),
    Feature(
        "sv.tt.plural_s",
        # only after a count: "en dollars värde" and "Oscars hund" are genitives
        rx(
            W + COUNT + r"\s+(?:dollars|euros|oscars|containers|studios|videos)" + E,
            replace=lambda m: re.sub(r"\w+$", lambda word: PLURAL[word.group().lower()], m.group()),
        ),
        'No plural "-s": write "flera dollar", "flera euro", "flera Oscar", "containrar", "videor".',
        "Lånet var på 5 miljoner dollars.",
        TT_ORDFORMER + '"Ändelsen s för att beteckna plural bör undvikas." "alltså inte dollars, euros, Oscars."',
        fault=True,
        tags=("advice",),
    ),
    Feature(
        "sv.tt.ett_massmedia",
        rx(W + r"ett\s+massmedia" + E, replace="ett massmedium"),
        'Write "ett massmedium"; "massmedia" is a plural.',
        "Tv är ett massmedia.",
        TT_ORDFORMER + '"Varianten massmedia kan accepteras men inte ett massmedia."',
        fault=True,
    ),
    Feature(
        "sv.tt.singular_media",
        # an adjective in -sk without the plural -a: "svensk media"
        rx(W + r"([a-zåäö]+sk)\s+media" + E, replace=r"\1a medier"),
        'Media is a plural: write "svenska medier", not "svensk media".',
        "Det har skrivits mycket i svensk media.",
        TT_ORDFORMER + '"Observera också att det inte heter svensk media, utan svenska medier, eller möjligen '
        'svenska media, eftersom både medier och media är pluralformer."',
        fault=True,
    ),
    Feature(
        "sv.tt.massmedia_compound",
        rx(W + r"massmedia([a-zåäö]{2,})", replace=r"massmedie\1"),
        'In a compound write "massmedie-": "massmedieforskning".',
        "Hon arbetar med massmediaforskning.",
        TT_VALJ + '"Vid sammansättning skrivs massmedie-, som i massmedieforskning."',
        fault=True,
    ),
    Feature(
        "sv.tt.ning",
        rx(W + r"(dump|jogg|kidnapp|mobb)ing((?:en|ar|arna|s)?)" + E, replace=r"\1ning\2"),
        'Write "dumpning", "joggning", "kidnappning", "mobbning".',
        "Skolan måste stoppa all mobbing.",
        TT_ORDFORMER + '"Vi skriver dumpning, joggning, kidnappning, mobbning, tågurspårning."',
        fault=True,
    ),
    Feature(
        "sv.tt.dom",
        # "dom" is also a court's verdict: hit only before a verb people take, and not after a
        # word that makes it a noun ("domstolens dom säger", "en dom säger")
        rx(
            W + r"(?<!s\s)(?<!\ben\s)(?<!\bdenna\s)dom(?=\s+(?:tycker|tyckte|tror|trodde|vet|visste|säger|sa|sade|vill|ville|känner|kände|"
            r"bor|bodde|gillar|älskar|behöver|brukar|orkar|hoppas|tänker|tänkte|jobbar|pratar)" + E + r")",
            replace="de",
        ),
        'Write "de" or "dem", not "dom".',
        "Dom tycker att det är fel.",
        TT_ORDFORMER + '"Vi skriver de och dem, inte dom."',
        fault=True,
    ),
    Feature(
        "sv.tt.ande_plural",
        rx(W + COUNT + r"\s+(?:ordföranden|sökanden|svaranden|resanden)" + E, replace=lambda m: m.group()[:-1]),
        'These take no plural ending: write "flera ordförande", "flera sökande".',
        "Det fanns tre sökanden till tjänsten.",
        TT_ORDFORMER + '"Ordförande, sökande, svarande, resande har i obestämd form pluralis inte någon '
        'ändelse: en ordförande, flera ordförande."',
        fault=True,
    ),
    Feature(
        "sv.tt.museum_accent",
        rx(W + r"(?:mus|jubil)é(?:um|et|ets|er|erna|ernas)" + E, replace=lambda m: m.group().replace("é", "e")),
        'No accent: write "museet", "museer", "jubileet", "jubileer".',
        "Vi besökte muséet i går.",
        TT_ORDFORMER + '"Ord som museum och jubileum skrivs utan accent i sin grundform och har därför heller '
        'ingen accent i bestämd form eller i pluralis: museet, jubileer."',
        fault=True,
    ),
    Feature(
        "sv.tt.kafe_accent",
        rx(W + r"(kaf)e(et|ets|er|erna|ernas)" + E, replace=r"\1é\2"),
        'Keep the accent: write "kaféet", "kaféer".',
        "Vi satt på kafeet hela dagen.",
        TT_ORDFORMER + '"Ett ord som kafé behåller sin accent i såväl bestämd form som i pluralis: kaféet, kaféer."',
        fault=True,
    ),
    Feature(
        "sv.tt.double_negation",
        rx(W + r"(?:knappast\s+(?:aldrig|inte|ingen|inget|inga|ingenting)|inte\s+varken)" + E),
        'Use one negation only: "knappast någonsin", or "varken ... eller" without "inte".',
        "De bästa filmerna får vi knappast aldrig se.",
        TT_ORDFORMER + '"I nekande sats får endast en negation eller ett nekande adverb användas."',
        fault=True,
    ),
    Feature(
        "sv.tt.synvinkel",
        # only the compounds: "ur en punkt" and "från en annan vinkel" can be literal
        rx(
            W + r"(?:från(\s+(?:\w+\s+){0,2}synvinkel\w*)|ur(\s+(?:\w+\s+){0,2}ståndpunkt\w*))" + E,
            replace=lambda m: "ur" + m.group(1) if m.group(1) else "från" + m.group(2),
        ),
        'Write "ur en synvinkel" and "från en ståndpunkt".',
        "Från en ekonomisk synvinkel är det rimligt.",
        TT_ORDFORMER + '"Notera att det heter ur en (syn)vinkel och från en (stånd)punkt."',
        fault=True,
    ),
    # ---------------------------------------------------------------- Allmänna skrivregler
    Feature(
        "sv.tt.skattereform",
        rx(W + r"skattereform\w*", replace=lambda m: SKATTEREFORM.get(m.group().lower())),
        'Write "skatteomläggning", not the loaded "skattereform", outside direct quotes.',
        "Regeringen presenterade en skattereform.",
        TT_ALLMANNA + '"Skriv till exempel inte skattereform utan skriv skatteomläggning om det inte rör sig '
        'om ett direkt citat."',
        fault=True,
    ),
    Feature(
        "sv.tt.swear_abbrev",
        rx(W + r"(?:f-n|j-la|j-lar|j-vlar|djeflar)" + E, replace=lambda m: SWEAR[m.group().lower()]),
        'Write swear words out in quotes, "fan", "jävlar", or leave them out.',
        "Vad f-n håller ni på med?",
        TT_ALLMANNA + '"Svordomar kan förekomma i direktcitat i TT-texter och skrivs då ut: fan, jävlar – inga '
        'förkortningar som f-n eller påhittigheter som djeflar eller liknande."',
        fault=True,
    ),
    # ---------------------------------------------------------------- Sammanskrivning och särskrivning
    Feature(
        "sv.tt.write_apart",
        # "i efterhand" (afterwards) is written together and stays fine
        rx(
            W + "(?:" + "|".join(APART).replace("efterhand", r"(?<!i\s)efterhand") + ")" + E,
            replace=lambda m: APART[m.group().lower()],
        ),
        'Write these apart: "i dag", "i stället", "framför allt", "till sist", "över huvud taget".',
        "Idag kom han istället för henne.",
        TT_SAMMANSKRIVNING + '"Skriv ihop:Skriv isär:" "i dag, i fred, i fråga (om), i gång, i går, i kapp, '
        'i kraft, i land, i sänder, i stånd, i stället (för)"',
        fault=True,
    ),
    Feature(
        "sv.tt.write_together",
        # only pairs that have no other reading: "allt för", "i fall", "i bland" left out;
        # "dess värre" not after a comma, where it is "desto värre" ("ju längre, dess värre")
        rx(
            W + r"(?:gent\s+emot|åter\s+igen|(?<!, )dess\s+värre|dess\s+förinnan|här\s+om\s+dagen|här\s+förleden|"
            r"i\s+hjäl|i\s+håg|i\s+hop|i\s+sär|ingen\s+stans|någon\s+stans|var\s+stans|å\s+nyo|å\s+sido|"
            r"för\s+visso|under\s+stundom|till\s+städes)" + E,
            replace=lambda m: "".join(m.group().split()),
        ),
        'Write these together: "gentemot", "återigen", "dessvärre", "ihjäl", "någonstans".',
        "Han körde åter igen ihjäl sig nästan.",
        TT_SAMMANSKRIVNING + '"Skriv ihop:Skriv isär:" "härförleden, häromdagen, härvidlag"',
        fault=True,
    ),
    # ---------------------------------------------------------------- Versalt eller gement
    Feature(
        "sv.tt.letter_abbrev_caps",
        # mid-sentence only: "U-länderna" may open a sentence
        rx(MID + r"[AIUPK]-(?:kass\w*|land\w*|länder\w*|piller\w*|plats\w*|märk\w*)", 0, replace=small_first),
        'These are abbreviations and take lower case: "a-kassa", "i-land", "u-land", "p-plats".',
        "Hon fick ersättning från A-kassan.",
        TT_VERSALER + '"Skilj mellan kategoribeteckningar (versal begynnelsebokstav) och förkortningar (gemen)."',
        fault=True,
    ),
    Feature(
        "sv.tt.ubat",
        rx(W + r"(?:u-båt\w*|k-pist\w*)", replace=lambda m: m.group().replace("-", "").lower()),
        'Write "ubåt" and "kpist" without a hyphen.',
        "En rysk U-båt sågs i skärgården.",
        TT_VERSALER + '"(ubåt och kpist skrivs dock utan bindestreck)"',
        fault=True,
    ),
    Feature(
        "sv.tt.government_caps",
        rx(MID + r"(?:[A-ZÅÄÖ][a-zåäö]+(?:departementet|utskottet)|Regeringen|Riksdagen)s?" + E, 0, replace=small_first),
        'Departments, the government and the parliament take lower case: "finansdepartementet", "riksdagen".',
        "Beslutet fattades av Finansdepartementet och Riksdagen.",
        TT_VERSALER + '"Departementen skrivs med liten begynnelsebokstav eftersom de är både namn och benämningar." '
        '"Regeringen, riksdagen, riksdagens utskott och institutioner skrivs med liten bokstav."',
        fault=True,
    ),
    Feature(
        "sv.tt.intercaps",
        rx(
            W + r"(?:iPhone|iPad|iPod|iMac|iTunes|iCloud|eBay|SpaceX|GöteborgsOperan|AstraZeneca|YouTube|"
            r"PayPal|PlayStation|LinkedIn|WhatsApp|TikTok|OpenAI)(?!\w)",
            0,
            replace=lambda m: NORMALISED.get(m.group()),
        ),
        'Normalise names with a capital inside: "Iphone", "Youtube", "Space X", "Astra Zeneca".',
        "Hon köpte en ny iPhone i går.",
        TT_VERSALER + '"Namn med exempelvis en versal mitt i ordet avviker från svenska skriftnormer och '
        'normaliseras därför i TT-texter." "Produktnamn med avvikande stavning normaliseras av TT i löpande text."',
        fault=True,
    ),
    # ---------------------------------------------------------------- Namn och titlar
    Feature(
        "sv.tt.title_caps",
        # mid-sentence and before a name; titles that open the names of streets and houses are
        # left out ("Kung Fu", "General Motors", "Prins Eugens Waldemarsudde", "Drottning Kristinas väg")
        rx(
            MID + r"(?:President|Statsminister|Premiärminister|Utrikesminister|Finansminister|Direktör|Påven)"
            r"\s+[A-ZÅÄÖ]",
            0,
            replace=small_first,
        ),
        'Titles take lower case: "president Obama", "drottning Silvia".',
        "Mötet leddes av President Obama.",
        TT_NAMN + '"TT skriver titlar med gemen begynnelsebokstav: direktör Vestberg, utrikesminister Bildt, '
        'teaterchef Ekman, lord Nelson, president Obama."',
        fault=True,
    ),
    Feature(
        "sv.tt.von_caps",
        rx(W + r"(?:Von|Af)\s+[A-ZÅÄÖ]", 0, replace=small_first),
        '"von" and "af" take lower case, even first in a sentence: "von Sydow".',
        "Von Sydow spelade huvudrollen.",
        TT_NAMN + '"Notera att af, de, von har gemen begynnelsebokstav även när de inleder en ny mening efter punkt."',
        fault=True,
    ),
    # ---------------------------------------------------------------- Välj rätt ord
    Feature(
        "sv.tt.hissa_halv_stang",
        rx(
            W + r"hissa((?:r|de|s|t|des)?)(\s+(?:\w+\s+)?flagg\w*\s+på\s+halv\s+stång)" + E,
            replace=lambda m: {"": "sänka", "r": "sänker", "de": "sänkte", "s": "sänks", "t": "sänkt",
                               "des": "sänktes"}[m.group(1).lower()] + m.group(2),
        ),
        'Write "sänka flaggan på halv stång".',
        "Man hissade flaggan på halv stång.",
        TT_VALJ + '"hissa flaggan på halv stångsänka flaggan på halv stång"',
        fault=True,
    ),
    Feature(
        "sv.tt.i_storre_grad",
        rx(W + r"i\s+större\s+grad" + E, replace="i högre grad"),
        'Write "i högre grad".',
        "Kvinnor drabbas i större grad.",
        TT_VALJ + '"i större gradi högre grad"',
        fault=True,
    ),
    Feature(
        "sv.tt.stangda_dorrar",
        rx(
            W + r"(?:(inför\s+)?lyckta|(inför\s+)stängda)\s+dörrar" + E,
            replace=lambda m: ("bakom " if m.group(1) or m.group(2) else "") + "stängda dörrar",
        ),
        'Write "bakom stängda dörrar" or "inom stängda dörrar".',
        "Förhandlingen hölls inför lyckta dörrar.",
        TT_VALJ + '"inför lyckta/ stängda dörrarinom (bakom) stängda dörrar" '
        '"TT skriver i stället bakom eller inom stängda dörrar."',
        fault=True,
    ),
    Feature(
        "sv.tt.ju_ju",
        # the first "ju" must take a comparative, so the particle "ju" is not hit;
        # "ju mer X och ju större Y, desto ..." is right, so the second may not follow "och"
        rx(
            W + r"ju\s+(?:\w+(?:are|re)|mer|fler|förr)\b[^.!?;]{0,80}?(?<!\boch)\s+ju\s+(?:\w+(?:are|re)|mer|fler|förr)"
            + E,
            replace=lambda m: re.sub(r"ju(\s+\S+)$", r"desto\1", m.group()),
        ),
        'Write "ju ... desto": "ju snabbare, desto bättre".',
        "Ju snabbare, ju bättre.",
        TT_VALJ + '"TT skriver dock av hävd ju – desto: ju finare du är, desto (dess) bättre tas du emot."',
        fault=True,
    ),
    Feature(
        "sv.tt.omstandig",
        rx(W + r"omständig((?:t|a)?)" + E, replace=r"omständlig\1"),
        'Write "omständlig", not "omständig".',
        "Det var en omständig process.",
        TT_VALJ + '"omständigomständlig"',
        fault=True,
    ),
    Feature(
        "sv.tt.orsaken_berodde",
        rx(W + r"orsaken\s+till\s+(?:\w+\s+){1,4}?berodde\s+på" + E),
        'Write "olyckan berodde på" or "orsaken till olyckan var".',
        "Orsaken till olyckan berodde på halka.",
        TT_VALJ + '"orsaken till olyckan berodde på…olyckan berodde på "',
        fault=True,
    ),
    Feature(
        "sv.tt.plastkirurg",
        rx(W + r"(plast)(kirurg\w*)", replace=r"\1ik\2"),
        'Write "plastikkirurg".',
        "Hon är plastkirurg i Lund.",
        TT_VALJ + '"plastkirurgplastikkirurg"',
        fault=True,
    ),
    Feature(
        "sv.tt.pa_grund_av_skal",
        # any "-skäl" after "på grund av" doubles the cause, as "åldersskäl" does
        rx(W + r"på\s+grund\s+(av\s+[a-zåäö]+skäl)" + E, replace=r"\1"),
        'Write "av åldersskäl", not "på grund av åldersskäl".',
        "Han avgick på grund av åldersskäl.",
        TT_VALJ + '"på grund av åldersskälav åldersskäl"',
        fault=True,
    ),
    Feature(
        "sv.tt.starta_upp",
        rx(W + r"(start(?:a|ar|ade|at|as|ades))\s+upp" + E, replace=r"\1"),
        'Write "starta", "börja" or "inleda", without "upp".',
        "Bolaget startade upp en ny fabrik.",
        TT_VALJ + '"starta uppstarta, börja, inleda"',
        fault=True,
    ),
    Feature(
        "sv.tt.standsratt",
        rx(W + r"(stånd)s(rätt\w*)", replace=r"\1\2"),
        'Write "ståndrätt".',
        "Han dömdes av en ståndsrätt.",
        TT_VALJ + '"ståndsrättståndrätt"',
        fault=True,
    ),
    Feature(
        "sv.tt.oppenhjartlig",
        rx(W + r"(öppenhjärt)l(ig\w*)", replace=r"\1\2"),
        'Write "öppenhjärtig".',
        "Det blev en öppenhjärtlig intervju.",
        TT_VALJ + '"öppenhjärtligöppenhjärtig"',
        fault=True,
    ),
    Feature(
        "sv.tt.datan",
        rx(W + r"fel\s+på\s+datan" + E),  # the computer or the data? Only the writer knows.
        'Write "fel på datorn" or "fel på datat".',
        "Det är fel på datan igen.",
        TT_VALJ + '"det är fel på datandet är fel på datorn (eller datat)"',
        fault=True,
    ),
    Feature(
        "sv.tt.tack_vare_bad",
        # only with a cause that is plainly bad; any other "tack vare" needs the sense
        rx(W + r"tack\s+vare(\s+(?:\w+\s+){0,2}(?:dålig\w*|missöde\w*))" + E, replace=r"på grund av\1"),
        'Use "tack vare" only for what one can be thankful for; else write "på grund av".',
        "Tack vare den dåliga sikten kom han undan.",
        TT_VALJ + '"Skriv inte: Tack vare den dåliga sikten fick gärningsmannen ett försprång."',
        fault=True,
    ),
    Feature(
        "sv.tt.omkom_efter",
        rx(
            W + r"omkom((?:mer|mit)?)(\s+efter\s+(?:\w+\s+){0,2}\w*olyck\w*)",
            replace=lambda m: {"": "avled", "mer": "avlider", "mit": "avlidit"}[m.group(1).lower()] + m.group(2),
        ),
        'Write "avled efter"; "omkomma" is only for death at the time of the accident.',
        "Mannen omkom efter olyckan på sjukhuset.",
        TT_VALJ + '"Skriv inte att någon ”omkom efter” en olycka."',
        fault=True,
    ),
    Feature(
        "sv.tt.kriminalvardsanstalt",
        rx(W + r"kriminalvårdsanstalt\w*"),
        'Write "fängelse", not "kriminalvårdsanstalt".',
        "Han sitter på en kriminalvårdsanstalt.",
        TT_VALJ + '"Skriv fängelse och inte kriminalvårdsanstalt."',
        fault=True,
    ),
    Feature(
        "sv.tt.ritualslakt",
        rx(W + r"(?:ritualslakt\w*|rituell\w*\s+slakt\w*)"),
        'Write "slakt enligt judisk (koscher) eller muslimsk (halal) tradition".',
        "Frågan om ritualslakt debatteras.",
        TT_VALJ + '"Skriv i stället om slakt enligt judisk (koscher) eller muslimsk (halal) tradition eller '
        'använd uttryck som den judiska eller muslimska slaktmetoden."',
        fault=True,
    ),
    Feature(
        "sv.tt.ansvar_attentat",
        rx(
            W + r"(?:ta|tar|tog|tagit)\s+på\s+sig\s+ansvaret\s+för\s+(?:\w+\s+){0,3}?"
            r"(?:attentat|dåd|attack|bomb|explosion|skjutning|angrepp|terror)\w*"
        ),
        'Avoid "ta på sig ansvaret" for an attack, as "ansvar" sounds good; write "säger sig ligga bakom".',
        "Gruppen tog på sig ansvaret för attentatet.",
        TT_VALJ + '"Undvik uttrycket ta på sig ansvaret för ett attentat eftersom ordet ansvar kan uppfattas positivt."',
        fault=True,
        tags=("advice",),
    ),
    Feature(
        "sv.tt.tilltalad",
        # only as the legal noun: "tilltalad av en främling" and "de tilltalade honom" are the verb
        rx(
            W + r"((?:den|de|två|tre|båda|flera)\s+)tilltalade" + E
            + r"(?!\s+(?:mig|dig|honom|henne|oss|er|dem|varandra|inte)\b)",
            replace=r"\1åtalade",
        ),
        'Write "den åtalade", not "den tilltalade".',
        "Den tilltalade nekade till brott.",
        TT_VALJ + '"Använd åtalad i stället."',
        fault=True,
    ),
    Feature(
        "sv.tt.fristalla",
        rx(W + r"friställ\w*"),
        'Write "säga upp", not the euphemism "friställa".',
        "Företaget friställer 200 anställda.",
        TT_VALJ + '"Friställa är en icke vedertagen förskönande omskrivning för att säga upp." '
        '"Den bör inte användas."',
        fault=True,
        tags=("advice",),
    ),
    Feature(
        "sv.tt.sparken",
        rx(W + r"(?:få|får|fick|fått)\s+sparken" + E),
        'Write "sägas upp" or "avskedas", not "få sparken".',
        "Tränaren fick sparken i går.",
        TT_VALJ + '"Sparka, att få sparken, sparkas, sparka folk är uttryck som blivit schabloner med '
        'oprecist innehåll." "Bör undvikas."',
        fault=True,
        tags=("advice",),
    ),
    Feature(
        "sv.tt.menade_han",
        # after a comma and before a stop, where it stands for "sade"; "Vad menade han?" is fine
        rx(r"(,\s*)menade(\s+(?:han|hon|de|hen))(?=\s*[.!?,])", replace=r"\1sade\2"),
        'Write "sade han", not "menade han", for what someone said.',
        "Det här är svårt, menade han.",
        TT_VALJ + '"Undvik verbet mena som synonym till säga." "Inte: Det här är svårt, menade han."',
        fault=True,
        tags=("advice",),
    ),
    Feature(
        "sv.tt.tungt_bevapnad",
        # only of robbers and police; a heavily armed army is right
        rx(
            W + r"(?:tungt\s+beväpna\w*\s+(?:rånare|polis|gärningsm)\w*|"
            r"(?:rånar|polis|gärningsm)\w*\s+(?:var|är)\s+tungt\s+beväpna\w*)",
            replace=lambda m: re.sub(r"(?i)tungt", "kraftigt", m.group()),
        ),
        'Write "kraftigt beväpnad" of robbers and police; "tungt beväpnad" is a military term.',
        "Två tungt beväpnade rånare tog sig in.",
        TT_VALJ + '"Skriv inte att rånarna eller poliserna var tungt beväpnade."',
        fault=True,
    ),
    Feature(
        "sv.tt.forvantas_dod",
        rx(
            W + r"((?:döds\w+|antalet\s+(?:döda|dödsoffer|omkomna|skadade))(?:\s+\w+){0,3}?\s+)förväntas" + E,
            replace=r"\1väntas",
        ),
        'Write "väntas" for what nobody hopes for: "dödssiffran väntas stiga".',
        "Dödssiffran efter skalvet förväntas stiga.",
        TT_VALJ + '"Skriv således inte: Dödssiffran efter skalvet förväntas stiga."',
        fault=True,
    ),
    # ---------------------------------------------------------------- by the data: modal particles
    Feature(
        "sv.particle.ju",
        rx(W + r"ju(?![\w-])(?!\s+(?:\w+(?:re|are)|mer|mera|fler|flera|förr|mest)\b)"),
        'The particle "ju" (as we both know). English has no word that calls for it.',
        "Vi vet ju detta allihop.",
        PARTICLE,
    ),
    Feature(
        "sv.particle.nog",
        rx(W + (
            r"(?:(?<!t )|"
            r"(?<=det ))(?<!nde )(?<!bra )(?<!nära )(?<!än )(?<!inte )(?<!aldrig är )nog(?![\w-])(?!\s+(?:med|"
            r"för|att|av)\b)(?!\s*[.,;:!?])"
        )),
        'The particle "nog" (I suppose, surely), which no single English word maps onto.',
        "Detta är nog så allvarligt.",
        PARTICLE + " On \"nog\": " + AIJMER_2016,
    ),
    Feature(
        "sv.particle.val",
        rx(W + (
            r"(?:är|var|har|hade|kan|kunde|ska|skall|blir|blev|finns|fanns|måste|bör|vill|gör)\s+(?:(?:det|"
            r"den|vi|ni|de|han|hon|man|jag|du|detta)\s+)?väl(?![\w-])(?!\s+(?!(?:inte|heller|knappast|just|"
            r"egentligen)\b)\w+(?:ad|at|ade|en|et|na|d|t|da|de|ta|te)\b)(?!\s+så\s+(?!att\b)\w)|"
            r"(?<![\w-])väl\s*\?"
        )),
        'The particle "väl" (surely, I hope), which no single English word maps onto.',
        "Precis så är det väl, fru minister?",
        PARTICLE + " On \"väl\": " + AIJMER_2015,
    ),
    Feature(
        "sv.particle.visst",
        rx(r"(?<!ett )(?<!\bi )(?<!med )(?<![\w-])visst" + E),
        'The particle "visst" (certainly, admittedly), which no single English word maps onto.',
        "Visst har det ett pris, men det är värt det.",
        PARTICLE,
    ),
    # ---------------------------------------------------------------- by the data: other particles, pronouns
    Feature(
        "sv.particle.namligen",
        rx(W + r"(?<![,:;–(\-]\s)(?<![,:;–(\-])nämligen" + E),
        'Explaining "nämligen" inside a clause. English has no word that calls for it.',
        "Jag anser nämligen att det är fel.",
        OURS + " (particles.namligen), led by the hypothesis of " + UNIQUE_ITEMS,
    ),
    Feature(
        "sv.particle.anda",
        rx(W + r"(?:ändå)" + E),
        'The particle "ändå" (all the same).',
        "Vi röstar ändå för förslaget.",
        OURS + " (particles.anda), led by the hypothesis of " + UNIQUE_ITEMS,
    ),
    Feature(
        "sv.particle.alltsa",
        rx(W + r"(?:alltså)" + E),
        'The particle "alltså" (so, that is to say), common in spoken Swedish; English "thus" or "so" also gives it.',
        "Problemet är alltså inte nytt.",
        OURS + " (particles.alltsa), led by the hypothesis of " + UNIQUE_ITEMS,
    ),
    Feature(
        "sv.particle.stance",
        rx(W + r"(?:egentligen|visserligen|i\s+och\s+för\s+sig|i\s+alla\s+fall)" + E),
        'A Swedish stance adverb: "egentligen", "visserligen", "i och för sig" or "i alla fall", which English words do not map onto.',
        "Det är egentligen ganska enkelt.",
        OURS + " (particles.stance), led by the hypothesis of " + UNIQUE_ITEMS,
    ),
    Feature(
        "sv.particle.da_inverted",
        rx(W + (
            r"(?:är|var|har|hade|kan|kunde|ska|skall|blir|blev|finns|fanns|måste|bör|borde|vill|ville|gör|"
            r"gjorde|går|skulle|kommer|får|fick|menar|anser|tycker|tror|talar|handlar|gäller|vet|ser|behöver|"
            r"står|ligger)\s+(?:det|den|vi|ni|de|han|hon|man|jag|du|detta|denna|dessa)\s+då"
        ) + E),
        'The particle "då" (then, in that case) after verb and subject, as in "finns det då"; English mostly has no word here.',
        "Hur ser det då ut?",
        OURS + " (particles.da_anaphoric), led by the hypothesis of " + UNIQUE_ITEMS,
    ),
    Feature(
        "sv.particle.da_straight",
        rx(W + (
            r"(?:det|den|vi|ni|de|han|hon|man|jag|du|detta|denna|dessa)\s+(?:är|var|har|hade|kan|kunde|ska|"
            r"skall|blir|blev|finns|fanns|måste|bör|borde|vill|ville|gör|gjorde|går|skulle|kommer|får|fick|"
            r"menar|anser|tycker|tror|talar|handlar|gäller|vet|ser|behöver|står|"
            r"ligger)\s+då(?![\w-])(?!\s+(?:det|den|vi|ni|de|han|hon|man|jag|du|detta|denna|dessa)\b)"
        )),
        'The particle "då" (then, in that case) after subject and verb, as in "vi får då"; English mostly has no word here.',
        "Vi har då ingenting att ta till.",
        OURS + " (particles.da_anaphoric), led by the hypothesis of " + UNIQUE_ITEMS,
    ),
    Feature(
        "sv.particle.naturligtvis",
        rx(W + r"naturligtvis" + E),
        'The adverb "naturligtvis" (of course).',
        "Vi har naturligtvis gjort andra studier.",
        OF_COURSE,
    ),
    Feature(
        "sv.particle.givetvis_forstas",
        rx(W + r"(?:givetvis|förstås(?!\s+som\b))" + E),
        'The adverbs "givetvis" and "förstås" (of course), which a translation picks more seldom than '
        '"naturligtvis".',
        "Det är förstås oerhört viktigt.",
        OF_COURSE,
    ),
    Feature(
        "sv.particle.dvs",
        rx(W + r"(?:dvs\.?|d\.v\.s\.?|det\s+vill\s+säga)" + E),
        'The marker "dvs." or "det vill säga", English "that is" or "i.e.", restating what was just said.',
        "Den första behandlar produkten, dvs. fonderna.",
        OURS + " (particles.dvs).",
    ),
    Feature(
        "sv.particle.nu",
        rx(
            r'(?<!^)(?<![.!?] )(?<![.!?]\" )(?<!^men )(?<!^och )(?<![.!?] men )(?<![.!?] och )(?<![\w-])nu(?![\w-])(?!\s+(?:när|'
            r'då|att)(?![\w-]))(?<!just nu)(?<!redan nu)(?<!till nu)(?<!än nu)(?<!förrän nu)'
        , re.IGNORECASE | re.MULTILINE),
        'The particle "nu" inside a clause, tying a claim to the moment, as in "om det nu är så".',
        "Vi har nu en möjlighet.",
        OURS_06 + " (particles.nu), first seen in the weights of a classifier, led by the hypothesis of " + UNIQUE_ITEMS,
    ),
    Feature(
        "sv.verb.particle",
        rx(W + (
            r"(?:(?:slå|slår|slog|slagit|slås|slogs|slagits)\s+(?:\w+\s+)?(?:fast|vakt\s+om)|(?:ställa|"
            r"ställer|ställde|ställt|stå|står|stod|stått)\s+(?:\w+\s+)?(?:sig\s+)?bakom|(?:lyfta|lyfter|lyfte|"
            r"lyft|lyfts)\s+(?:\w+\s+)?fram|(?:gå|går|gick|gått)\s+ut\s+på|(?:ta|tar|tog|"
            r"tagit)\s+(?:\w+\s+)?tag\s+i|(?:sätta|sätter|satte|satt|dra|drar|drog|dragit)\s+(?:\w+\s+)?igång|"
            r"(?:komma|kommer|kom|kommit)\s+(?:\w+\s+)?fram\s+till)"
        ) + E),
        'A particle verb such as "slå fast" or "lyfta fram", where English has one verb, "establish" or "highlight".',
        "Vi vill slå fast en sak.",
        OURS + " (particles.particle_verbs), led by the hypothesis of " + UNIQUE_ITEMS,
    ),
    Feature(
        "sv.verb.ta_itu_med",
        rx(W + r"(?:ta|tar|tog|tagit|tas|togs|tagits)\s+(?:\w+\s+)?itu\s+med" + E),
        'The particle verb "ta itu med", the usual Swedish for English "tackle", "address" or "deal with".',
        "Vi måste ta itu med problemet.",
        OURS + " (particles.ta_itu_med). Listed among native particle verbs in its catalogue, it leans the other way.",
    ),
    Feature(
        "sv.pronoun.man",
        rx(W + r"(?<!en )(?<!den )man(?![\w-])(?!\s+och\s+kvinn)"),
        'The pronoun "man" for people in general, where English has "you", "we", "one" or a passive.',
        "Så kan man inte göra.",
        OURS + " (particles.generic_man), led by the hypothesis of " + UNIQUE_ITEMS,
    ),
    Feature(
        "sv.pronoun.det_ar",
        rx(W + (
            r'(?:(?<!^)(?<![.!?] )(?<![.!?]\" )(?<!^men )(?<!^och )(?<![.!?] men )(?<![.!?] och )det\s+(?:är|'
            r'var)|(?:är|var)\s+det)'
        ) + E, re.IGNORECASE | re.MULTILINE),
        'A light "det" with "är" or "var", as in "det är viktigt att", where English often has "this is" or a personal subject.',
        "Jag tror att det är viktigt.",
        OURS + " (particles.copular_det).",
    ),
    Feature(
        "sv.pronoun.poss_first",
        rx(W + r"(?:min|mitt|mina|vår|vårt|våra)" + E),
        'A possessive "min" or "vår", which English needs ("our citizens") where Swedish can use the definite form ("medborgarna").',
        "Vi lade fram vår åsikt.",
        OURS + " (particles.poss_1st); pronouns as a feature are from " + VOLANSKY,
    ),
    Feature(
        "sv.pronoun.poss_third",
        rx(W + r"(?:hans|hennes|deras|(?<!innan )(?<!sedan )(?<!till )dess)" + E),
        'A possessive "hans", "hennes", "deras" or "dess", for English "his", "her", "their" or "its".',
        "Kommissionen och dess ordförande har svarat.",
        OURS + " (particles.poss_3rd).",
    ),
    Feature(
        "sv.pronoun.han_hon",
        rx(W + r"(?:hon|han)" + E),
        'The pronouns "han" and "hon", where Swedish can also repeat a title or a name.',
        "Han har mitt fulla stöd.",
        OURS + " (particles.han_hon). It leans the other way from " + VOLANSKY + ', who find "he" and "she" typical of original English.',
    ),
    Feature(
        "sv.pronoun.ni",
        rx(W + r"ni" + E),
        'The pronoun "ni", for an English "you" said to the listeners or meant as anyone, counted against "man".',
        "Är det vad ni menar?",
        OURS + " (particles.ni_vs_man).",
    ),
    # ---------------------------------------------------------------- by the data: everyday against formal words
    Feature(
        "sv.future.kommer_att",
        rx(W + (
            r"kommer\s+(?:(?:inte|också|även|nog|säkert|sannolikt|förmodligen|troligen|troligtvis|alltid|"
            r"aldrig|därför|då|nu|snart|därmed|dessutom|jag|vi|ni|de|det|den|detta|man|han|hon)\s+)?att"
        ) + E),
        'Future with "kommer att", where English has "will"; for what is intended Swedish says "ska".',
        "Vi kommer att sakna er.",
        OURS + " (register.kommer_att_vs_ska).",
    ),
    Feature(
        "sv.future.ska",
        rx(W + r"(?:ska|skall)" + E),
        'Future and intention with "ska" or "skall", the Swedish default.',
        "Vad skall vi då göra?",
        OURS + " (register.kommer_att_vs_ska). It turns around a finding of " + DANIELSSON + ', where "skall" is '
        'a keyword of translated Swedish and "ska" of original: counted together, both lean native.',
    ),
    Feature(
        "sv.calque.skulle_vilja",
        rx(W + (
            r"(?:jag|vi)\s+skulle\s+(?:vilja|önska)(?![\w-])|(?<![\w-])skulle\s+(?:jag|vi)\s+(?:vilja|önska)"
        ) + E),
        'From English "I would like to"; Swedish says "jag vill".',
        "Jag skulle vilja lugna dem.",
        OURS + " (register.skulle_vilja_vs_vill): a candidate by judgement, kept because it leans.",
    ),
    Feature(
        "sv.verb.jag_vill",
        rx(W + r"(?:jag|vi)\s+vill(?![\w-])|(?<![\w-])vill\s+(?:jag|vi)" + E),
        'The direct "jag vill" or "vi vill" (I want to), where English often softens to "I would like to".',
        "Jag vill ge två svar.",
        OURS + " (register.skulle_vilja_vs_vill).",
    ),
    Feature(
        "sv.verb.tycka",
        rx(W + r"tyck(?:er|te|a|t)" + E),
        'The everyday verb "tycka" for an opinion, where a translation takes "anse".',
        "Det tycker vi är bra.",
        DANIELSSON + ', where "tycker att det här" is typical of original Swedish; widened to the verb in '
        "translationese-swe on 2026-11-05 (register.tycker_vs_anser).",
    ),
    Feature(
        "sv.verb.anse",
        rx(W + r"(?:anse|anser|ansåg|ansett)" + E),
        'The formal opinion verb "anse", where English has "think", "believe" or "consider".',
        "Vi anser att det är en bra idé.",
        OURS + " (register.tycker_vs_anser).",
    ),
    Feature(
        "sv.word.valdigt",
        rx(W + r"väldigt" + E),
        'The spoken intensifier "väldigt" (very), where English "very" is also given as the more formal "mycket".',
        "Jag är väldigt glad för detta.",
        DANIELSSON + ', which lists "väldigt" as a keyword of original Swedish.',
    ),
    Feature(
        "sv.word.mycket_adjective",
        rx(W + (
            r"mycket\s+(?:\w+(?:ig|igt|iga|lig|ligt|liga|sam|samt|samma|isk|iskt|iska|bar|bart|bara|ad|at|ade|"
            r"ande)|bra|stor\w*|viktig\w*|god\w*|svår\w*|allvarlig\w*|positiv\w*|tydlig\w*|starkt?|hög\w*|"
            r"lång\w*|liten|litet|små)"
        ) + E),
        'The formal "mycket" before an adjective, the usual match for English "very".',
        "Jag är mycket tacksam för det.",
        OURS + " (register.valdigt_vs_mycket), as the counterpart of \"väldigt\", a keyword of original Swedish in " + DANIELSSON,
    ),
    Feature(
        "sv.word.sjalvklart",
        rx(W + r"(?:självklart)" + E),
        'The stance adverb "självklart" (of course), where English "of course" is also given as "naturligtvis" or "givetvis".',
        "Jag är självklart inte helt nöjd.",
        OURS + " (register.sjalvklart).",
    ),
    Feature(
        "sv.pronoun.den_har",
        rx(W + r"(?:den|det|de|dom)\s+här" + E),
        'The spoken demonstrative "den här", "det här" or "de här" (this), beside the written "denna" or "detta".',
        "Det här är helt fel.",
        OURS + " (register.dem_har_rate). It turns around " + DANIELSSON + ', read as finding "den här" typical '
        'of original Swedish: in Europarl it leans the other way.',
    ),
    Feature(
        "sv.word.bland_annat",
        rx(W + r"bland\s+annat(?![\w-])|(?<![\w-])bl\.\s?a\."),
        '"bland annat" (among other things), where English has "including" or "such as".',
        "Det handlar bland annat om säkerhet.",
        OURS + " (register.bland_annat), led by the hypothesis of " + UNIQUE_ITEMS,
    ),
    Feature(
        "sv.connective.samt",
        rx(W + r"(?:samt)" + E),
        'The formal "samt" (and also), for which English has only "and".',
        "Det gäller de miljömässiga frågorna samt etisk hänsyn.",
        OURS + " (register.samt), led by the hypothesis of " + UNIQUE_ITEMS + "; translationese-swe "
        "had first guessed it leans the other way.",
    ),
    Feature(
        "sv.word.bra",
        rx(W + r"(?:bra)" + E),
        'The plain evaluative "bra" (good), where English also has "welcome" or "positive".',
        "Det är bra att vi har en debatt.",
        OURS + " (register.bra).",
    ),
    Feature(
        "sv.verb.bli",
        rx(W + r"(?:bli|blir|blev|blivit|bliva|blivande)" + E),
        'The verb "bli", where English has "will be", "become" or "get", or a passive with "be".',
        "Det blir svårt att enas.",
        OURS_06 + " (register.bli). " + FREDRIKSSON + ' finds the "bli" passive marginal among the passives; '
        "translationese-swe took that to hold for original Swedish and expected \"bli\" to lean translated; "
        "counted, it leans the other way.",
    ),
    Feature(
        "sv.verb.tro",
        rx(W + r"(?:tror)" + E),
        'The everyday opinion verb "tror" (I think), where English "I believe" is also given as "anser".',
        "Jag tror att det är viktigt.",
        OURS_06 + " (register.tror); translationese-swe had first guessed it leans the other way.",
    ),
    Feature(
        "sv.verb.handlar_om",
        rx(W + r"(?:handlar|handlade)\s+(?:\w+\s+)?om" + E),
        'The frame "det handlar om" (it is about), where English has "it is a question of" or "this concerns".',
        "Det handlar om säkerhet.",
        OURS_06 + " (register.handlar_om).",
    ),
    Feature(
        "sv.verb.far",
        rx(W + r"(?:får)" + E),
        'The verb "får", which English splits into "get", "receive", "may" and "be allowed".',
        "Vi får inte glömma detta.",
        OURS_06 + " (register.far), led by the hypothesis of " + UNIQUE_ITEMS,
    ),
    # ---------------------------------------------------------------- by the data: word for word from English
    Feature(
        "sv.calque.faktum",
        rx(W + r"(?:det\s+faktum|faktumet)\s+att" + E),
        'Word for word from English "the fact that"; Swedish needs only "att".',
        "Jag välkomnar det faktum att vi tar tag i det här.",
        CALQUE,
    ),
    Feature(
        "sv.calque.forst_av_allt",
        rx(W + r"först\s+av\s+allt" + E),
        'Word for word from English "first of all"; Swedish says "först och främst".',
        "Först av allt vill jag tacka er.",
        CALQUE,
    ),
    Feature(
        "sv.calque.spendera",
        rx(W + r"spender(?:a|ar|ade|at|as|ades)" + E),
        'From English "spend"; Swedish says "lägga pengar på", "använda", "tillbringa".',
        "Vi spenderar för mycket pengar.",
        CALQUE,
    ),
    Feature(
        "sv.calque.pa_marken",
        rx(W + r"på\s+marken(?![\w-])(?!\s+(?:i|vid|nära)(?![\w-]))"),
        'Word for word from English "on the ground"; Swedish says "på plats" or "i praktiken".',
        "Vi måste se resultat på marken.",
        CALQUE,
    ),
    Feature(
        "sv.calque.pa_basis",
        rx(W + (
            r"på\s+(?:daglig|regelbunden|permanent|tillfällig|årlig|löpande|individuell|bilateral|ad\s+hoc|"
            r"kontinuerlig|systematisk)\s+basis"
        ) + E),
        'Word for word from English "on a daily basis"; Swedish says "dagligen" or "regelbundet".',
        "Vi träffas på regelbunden basis.",
        CALQUE,
    ),
    Feature(
        "sv.calque.med_detta_sagt",
        rx(W + r"med\s+(?:det|detta)\s+sagt" + E),
        'Word for word from English "having said that"; Swedish says "samtidigt" or "trots det".',
        "Med det sagt så tror jag på subsidiaritet.",
        CALQUE,
    ),
    Feature(
        "sv.calque.pa_samma_gang",
        rx(W + r"på\s+samma\s+gång" + E),
        'Word for word from English "at the same time"; Swedish says "samtidigt".',
        "Jag tvingas nu behandla två olika ämnen på samma gång.",
        CALQUE,
    ),
    Feature(
        "sv.calque.tydligt_att",
        rx(r"(?:(?<![\w-])det\s+(?:är|var|blir)|(?<![\w-])är\s+det)\s+(?:\w+\s+)?tydligt\s+att" + E),
        'Word for word from English "it is clear that"; Swedish says "det är klart att" or "det står klart att".',
        "Det är ganska tydligt att rökning är en fara för hälsan.",
        CALQUE,
    ),
    Feature(
        "sv.calque.de_av_oss",
        rx(W + r"de\s+av\s+oss" + E),
        'Word for word from English "those of us who"; Swedish says "vi som".',
        "De av oss som bor här vet det.",
        CALQUE,
    ),
    Feature(
        "sv.calque.i_det_forflutna",
        rx(W + r"i\s+det\s+förflutna" + E),
        'Word for word from English "in the past"; Swedish says "tidigare" or "förr".',
        "Så var det i det förflutna.",
        CALQUE,
    ),
    Feature(
        "sv.calque.i_det_att",
        rx(W + r"i\s+det\s+att" + E),
        'Word for word from English "in that"; Swedish says "genom att" or "i och med att".',
        "Förslaget är bra i det att det sparar pengar.",
        CALQUE,
    ),
    Feature(
        "sv.calque.med_avseende_pa",
        rx(W + r"med\s+avseende\s+på" + E),
        'Word for word from English "with regard to"; Swedish says "när det gäller" or "beträffande".',
        "Enighet har ännu inte nåtts med avseende på de övriga.",
        CALQUE,
    ),
    Feature(
        "sv.calque.nar_det_ror",
        rx(W + r"när\s+det\s+rör(?![\w-])(?!\s+sig(?![\w-]))"),
        'Word for word from English "as regards"; Swedish says "när det gäller" or "vad gäller".',
        "Vi är eniga när det rör denna fråga.",
        CALQUE,
    ),
    Feature(
        "sv.calque.rorande",
        rx(r'(?:^|(?<=[.!?] )|(?<=[.!?]\" ))rörande' + E, re.IGNORECASE | re.MULTILINE),
        'Word for word from English "Regarding" at the start of a sentence; Swedish says "När det gäller" or "Vad gäller".',
        "Rörande budgeten har vi inga invändningar.",
        CALQUE,
    ),
    Feature(
        "sv.calque.kanner_till_att",
        rx(W + r"kän(?:na|ner|de|t)\s+till\s+att" + E),
        'Word for word from English "be aware that"; Swedish says "vet att" or "är medveten om att".',
        "Vi känner till att det finns problem.",
        CALQUE,
    ),
    Feature(
        "sv.calque.mojligt_for",
        rx(W + (
            r"(?:göra|gör|gjorde|gjort|görs)\s+det\s+möjligt\s+för(?![\w-])|(?<![\w-])möjligt\s+för\s+(?:oss|"
            r"dem|mig|er|dig|honom|henne)\s+att"
        ) + E),
        'Word for word from English "make it possible for X to"; Swedish says "möjliggöra" or "ge X möjlighet att".',
        "Det gör det möjligt för oss att agera.",
        CALQUE,
    ),
    Feature(
        "sv.calque.detta_sarskilda",
        rx(W + r"(?:denna|detta|dessa|den\s+här|det\s+här|de\s+här)\s+(?:särskilda|speciella)" + E),
        'Word for word from English "this particular"; Swedish says "just detta" or "den här".',
        "Vi måste lära av varandra inom detta speciella område.",
        CALQUE,
    ),
    Feature(
        "sv.calque.lat_oss_vara_tydliga",
        rx(W + (
            r"låt\s+(?:oss|mig)\s+vara\s+(?:tydliga|tydlig|ärliga|ärlig|klara|klar|realistiska|uppriktiga|"
            r"uppriktig|helt)"
        ) + E),
        'Word for word from English "let us be clear"; Swedish says "låt mig säga klart" or "ärligt talat".',
        "Låt oss vara helt klara med saken.",
        CALQUE,
    ),
    Feature(
        "sv.calque.tycks_mig",
        rx(W + r"(?:tycks|förefaller|verkar)\s+mig" + E),
        'Word for word from English "it seems to me"; Swedish says "jag tycker" or "jag anser".',
        "Det förefaller mig vara tämligen ovidkommande.",
        CALQUE,
    ),
    Feature(
        "sv.calque.haller_fullstandigt_med",
        rx(W + r"(?:håller|höll|hålla)\s+(?:\w+\s+)?fullständigt\s+med" + E),
        'Word for word from English "I fully agree"; Swedish says "jag håller helt med" or "jag instämmer helt".',
        "Jag håller fullständigt med om det.",
        CALQUE,
    ),
    Feature(
        "sv.calque.inflytande_pa",
        rx(W + r"inflytande(?:t)?\s+på" + E),
        'Word for word from English "influence on"; Swedish says "inflytande över".',
        "De har stort inflytande på politiken.",
        CALQUE,
    ),
    Feature(
        "sv.calque.under_dessa_omstandigheter",
        rx(W + r"under\s+(?:dessa|sådana|de\s+här)\s+omständigheter" + E),
        'Word for word from English "under these circumstances"; Swedish says "i det läget" or "under sådana förhållanden".',
        "Vad borde EU göra under dessa omständigheter?",
        CALQUE,
    ),
    Feature(
        "sv.calque.harda_arbete",
        rx(W + r"(?:hårda|hårt)\s+arbete" + E),
        'Word for word from English "hard work"; Swedish says "det stora arbete" or "det omfattande arbete".',
        "Jag gör detta som ett erkännande av deras hårda arbete.",
        CALQUE,
    ),
    Feature(
        "sv.calque.misslyckande_att",
        rx(W + r"misslyckande(?:t|n|na)?\s+(?:med\s+)?att" + E),
        'Word for word from English "failure to"; Swedish says "att X inte har lyckats" or "X:s oförmåga att".',
        "Regeringens misslyckande med att agera är allvarligt.",
        CALQUE,
    ),
    Feature(
        "sv.calque.ta_en_titt",
        rx(W + r"(?:ta|tar|tog|tagit)\s+en\s+(?:\w+\s+)?titt" + E),
        'Word for word from English "take a look"; Swedish says "titta på" or "granska".',
        "Vi behöver ta en ny titt på vart vi är på väg.",
        CALQUE,
    ),
    Feature(
        "sv.calque.det_slags",
        rx(W + r"(?:det|den|detta|denna)\s+slags" + E),
        'Word for word from English "that kind of"; Swedish says "den sortens" or "sådan".',
        "Det är mycket viktigt att de ingår i detta slags system.",
        CALQUE,
    ),
    Feature(
        "sv.calque.det_antal",
        rx(W + r"det\s+antal" + E),
        'Word for word from English "the number of"; Swedish says "antalet".',
        "Vi följer det antal flyktingar som kommer.",
        CALQUE,
    ),
    Feature(
        "sv.calque.skalet_till_varfor",
        rx(W + (
            r"(?:skäl|skälet|skälen|anledning|anledningen|anledningar|orsak|orsaken|orsakerna|förklaring|"
            r"förklaringen|förklaringar)\s+till\s+varför"
        ) + E),
        'Word for word from English "the reason why"; Swedish says "skälet till att".',
        "Det är skälet till varför vi röstar nej.",
        CALQUE,
    ),
    Feature(
        "sv.calque.vid_en_tid_da",
        rx(W + r"vid\s+en\s+tid(?:punkt)?\s+(?:då|när)" + E),
        'Word for word from English "at a time when"; Swedish says "i en tid då" or "nu när".',
        "Detta sker vid en tid då många saknar arbete.",
        CALQUE,
    ),
    Feature(
        "sv.calque.i_sig_sjalv",
        rx(W + r"i\s+sig\s+själv(?:t|a)?" + E),
        'Word for word from English "in itself"; Swedish says "i sig".',
        "Detta borde i sig själv ge upphov till oro.",
        CALQUE,
    ),
    Feature(
        "sv.calque.i_ett_forsok_att",
        rx(W + r"i\s+ett\s+försök\s+att" + E),
        'Word for word from English "in an attempt to"; Swedish says "för att försöka" or "i syfte att".',
        "De sänkte priset i ett försök att locka kunder.",
        CALQUE,
    ),
    Feature(
        "sv.calque.bara_ratt_att",
        rx(W + (
            r"(?:bara|endast)\s+(?:rätt|riktigt|rimligt|rättvist)(?:\s+och\s+(?:riktigt|rimligt|korrekt|"
            r"lämpligt))?\s+att(?![\w-])|(?<![\w-])rätt\s+och\s+riktigt"
        ) + E),
        'Word for word from English "it is only right and proper that"; Swedish says "det är rimligt att" or "det är självklart att".',
        "Det är bara rätt att de får betalt.",
        CALQUE,
    ),
    Feature(
        "sv.calque.argumentera_att",
        rx(W + r"argumenter(?:a|ar|ade|at)\s+att" + E),
        'Word for word from English "argue that"; Swedish says "hävda att" or "anföra att".',
        "Hon argumenterade att reformen behövs.",
        CALQUE,
    ),
    Feature(
        "sv.calque.rora_oss_framat",
        rx(W + r"(?:röra|rör)\s+(?:oss|sig)\s+framåt" + E),
        'Word for word from English "move forward"; Swedish says "gå vidare" or "komma framåt".',
        "Vi har sålunda en plattform från vilken vi kan röra oss framåt.",
        CALQUE,
    ),
    Feature(
        "sv.calque.jamn_spelplan",
        rx(W + r"(?:jämn|jämna|plan|lika)\s+spelplan"),
        'Word for word from English "level playing field"; Swedish says "lika villkor" or "lika konkurrensvillkor".',
        "Företagen behöver en jämn spelplan.",
        CALQUE,
    ),
    Feature(
        "sv.calque.sa_vi",
        rx(
            r'(?:^|(?<=[.!?] )|(?<=[.!?]\" ))så\s+(?:vi|jag|det|de|ni|man|han|hon|den|'
            r'detta)(?= )(?!\s+att(?![\w-]))'
        , re.IGNORECASE | re.MULTILINE),
        'Word for word from English "So we", subject before verb; Swedish says "Så måste vi" or "Därför".',
        "Så vi är medvetna om problemen.",
        CALQUE,
    ),
    Feature(
        "sv.calque.de_senaste_tva",
        rx(W + r"de\s+senaste\s+(?:två|tre|fyra|fem|sex|sju|åtta|nio|tio|elva|tolv|femton|tjugo)" + E),
        'Word for word from English "the last two"; Swedish says "de två senaste".',
        "Det har vi sett de senaste två åren.",
        CALQUE,
    ),
    Feature(
        "sv.calque.denna_eftermiddag",
        rx(W + r"(?:denna|den\s+här)\s+(?:eftermiddag|förmiddag|morgon|kväll)" + E),
        'Word for word from English "this afternoon"; Swedish says "i eftermiddag" or "i kväll".',
        "Vi ses denna eftermiddag.",
        CALQUE,
    ),
    Feature(
        "sv.calque.en_fraga_om",
        rx(W + r"(?:är|var|blir)\s+en\s+fråga\s+om" + E),
        'Word for word from English "it is a question of"; Swedish says "det är fråga om".',
        "Detta är en fråga om jämlikhet för alla patienter i Europa.",
        CALQUE,
    ),
    Feature(
        "sv.calque.basta_praxis",
        rx(W + r"bästa\s+(?:praxis|metoder|metod|praxisen)" + E),
        'Word for word from English "best practice"; Swedish says "goda exempel" or "beprövade metoder".',
        "Vi måste lära av bästa praxis.",
        CALQUE,
    ),
    Feature(
        "sv.calque.valkomna",
        rx(W + r"välkomna(?:r|de|t)?" + E),
        'From English "welcome (a proposal)"; Swedish says "jag ser positivt på" or "jag gläder mig åt".',
        "Vi välkomnar förslaget.",
        CALQUE,
    ),
    Feature(
        "sv.calque.sakerstalla",
        rx(W + r"säkerställ(?:a|er|de|t|s|des)" + E),
        'From English "ensure"; Swedish says "se till att".',
        "Vi måste säkerställa att reglerna följs.",
        CALQUE,
    ),
    Feature(
        "sv.calque.se_fram_emot",
        rx(W + r"(?:ser|såg|se|sett)\s+fram\s+emot" + E),
        'Word for word from English "look forward to"; Swedish says "hoppas på" or "glädja sig åt".',
        "Jag ser fram emot framtiden.",
        CALQUE,
    ),
    Feature(
        "sv.calque.gor_mening",
        rx(W + (
            r"(?:gör|göra|gjorde|gjort|görs)\s+(?:(?:ingen|inte|mer|mycket|någon|ju|verkligen|faktiskt|"
            r"fortfarande)\s+)?mening"
        ) + E),
        'Word for word from English "make sense"; Swedish says "vara vettigt" or "gå ihop".',
        "Det gör ingen mening att vänta.",
        CALQUE_06,
    ),
    Feature(
        "sv.calque.kan_inte_vanta",
        rx(W + r"kan\s+(?:inte|knappt)\s+vänta\s+(?:på|med)\s+att\s+få" + E),
        'Word for word from English "cannot wait to"; Swedish says "längtar efter att" or "kan knappt bärga mig".',
        "Jag kan inte vänta på att få se den.",
        CALQUE_06,
    ),
    Feature(
        "sv.calque.tanka_igen",
        rx(W + r"tänk(?:a|er|te|t)?\s+igen" + E),
        'Word for word from English "think again"; Swedish says "tänka om".',
        "Vi måste tänka igen det här.",
        CALQUE_06,
    ),
    Feature(
        "sv.calque.mark_mina_ord",
        rx(W + r"märk\s+(?:väl\s+)?(?:mina|våra)\s+ord" + E),
        'Word for word from English "mark my words"; Swedish says "kom ihåg vad jag säger".',
        "Märk mina ord, det kommer att gå fel.",
        CALQUE_06,
    ),
    Feature(
        "sv.calque.over_manen",
        rx(W + r"(?:är|var|blev|vara|bli|blir)\s+(?:helt\s+|alldeles\s+)?över\s+månen" + E),
        'Word for word from English "over the moon"; Swedish says "i sjunde himlen" or "överlycklig".',
        "Hon var helt över månen.",
        CALQUE_06,
    ),
    Feature(
        "sv.calque.fasta_vikt_till",
        rx(W + (
            r"fäst(?:a|er|e|es|s|ade|at)?\s+(?:\w+\s+){0,2}?(?:vikt|betydelse|avseende|uppmärksamhet)\s+till"
        ) + E),
        'Word for word from English "attach importance to"; Swedish says "fästa vikt vid".',
        "Vi fäster stor vikt till frågan.",
        CALQUE_06,
    ),
    Feature(
        "sv.calque.i_en_vidare_mening",
        rx(W + r"i\s+en\s+(?:större|bredare|vidare)\s+mening" + E),
        'Word for word from English "in a wider sense"; Swedish says "i vidare mening" or "i ett större perspektiv".',
        "I en vidare mening gäller det alla.",
        CALQUE_06,
    ),
    Feature(
        "sv.calque.medan_vi_talar",
        rx(W + r"medan\s+vi\s+talar(?![\w-])(?!\s+om(?![\w-]))"),
        'Word for word from English "as we speak"; Swedish says "just nu" or "i detta nu".',
        "Medan vi talar dör människor.",
        CALQUE_06,
    ),
    Feature(
        "sv.calque.i_slutet_av_dagen",
        rx(W + r"i\s+slutet\s+av\s+dagen" + E),
        'Word for word from English "at the end of the day"; Swedish says "när allt kommer omkring" or "i slutändan".',
        "I slutet av dagen bestämmer väljarna.",
        CALQUE_06,
    ),
    Feature(
        "sv.calque.i_sammanhanget_av",
        rx(W + r"i\s+(?:kontexten|sammanhanget)\s+av" + E),
        'Word for word from English "in the context of"; Swedish says "i samband med" or "inom ramen för".',
        "Detta ska ses i sammanhanget av reformen.",
        CALQUE_06,
    ),
    Feature(
        "sv.calque.for_att_vara_arlig",
        rx(W + r"för\s+att\s+vara\s+(?:helt\s+)?(?:ärlig|ärliga|uppriktig|uppriktiga)" + E),
        'Word for word from English "to be honest"; Swedish says "ärligt talat" or "uppriktigt sagt".',
        "För att vara ärlig är jag besviken.",
        CALQUE_06,
    ),
    Feature(
        "sv.calque.komma_upp_med",
        rx(W + r"(?:komma|kommer|kommit|kom)\s+upp\s+med" + E),
        'Word for word from English "come up with"; Swedish says "komma med" or "komma på".',
        "Vi måste komma upp med en lösning.",
        CALQUE_06,
    ),
    Feature(
        "sv.calque.i_en_position_att",
        rx(W + (
            r"i\s+en\s+(?:\w+\s+)?position\s+att\s+(?!(?:jag|vi|ni|de|man|han|hon|det|den|du)(?![\w-]))"
        )),
        'Word for word from English "in a position to"; Swedish says "kunna" or "ha möjlighet att".',
        "Vi är inte i en position att svara.",
        CALQUE_06,
    ),
    Feature(
        "sv.calque.med_respekt_till",
        rx(W + r"med\s+respekt\s+till" + E),
        'Word for word from English "with respect to"; Swedish says "med hänsyn till" or "när det gäller".',
        "Med respekt till budgeten har vi frågor.",
        CALQUE_06,
    ),
    Feature(
        "sv.calque.betala_uppmarksamhet",
        rx(W + r"betal(?:a|ar|ade|at)\s+uppmärksamhet" + E),
        'Word for word from English "pay attention"; Swedish says "ägna uppmärksamhet" or "uppmärksamma".',
        "Vi måste betala uppmärksamhet åt detta.",
        CALQUE_06,
    ),
    Feature(
        "sv.calque.inte_for_att_namna",
        rx(W + r"inte\s+för\s+att\s+nämna" + E),
        'Word for word from English "not to mention"; Swedish says "för att inte tala om".',
        "Det kostar tid, inte för att nämna pengar.",
        CALQUE_06,
    ),
    Feature(
        "sv.calque.en_gang_och_for_alla",
        rx(W + r"en\s+gång\s+och\s+för\s+alla" + E),
        'Word for word from English "once and for all"; Swedish says "en gång för alla".',
        "Vi måste lösa det en gång och för alla.",
        CALQUE_06,
    ),
    Feature(
        "sv.calque.nar_allt_ar_sagt_och_gjort",
        rx(W + r"när\s+allt\s+är\s+sagt\s+och\s+gjort" + E),
        'Word for word from English "when all is said and done"; Swedish says "när allt kommer omkring".',
        "När allt är sagt och gjort vann vi.",
        CALQUE_06,
    ),
    Feature(
        "sv.word.klart_att",
        rx(r"(?:(?<![\w-])det\s+(?:är|var)|(?<![\w-])är\s+det)\s+klart\s+att" + E),
        'Native Swedish for English "it is clear that", where the word-for-word form is "det är tydligt att".',
        "Det är klart att det finns ett svar på dessa frågor.",
        OURS + " (calques.native_counterparts).",
    ),
    Feature(
        "sv.word.inflytande_over",
        rx(W + r"inflytande(?:t)?\s+över" + E),
        'Native Swedish for English "influence on", where the word-for-word form is "inflytande på".',
        "Kommissionen ska ha inflytande över detta.",
        OURS + " (calques.native_counterparts).",
    ),
    Feature(
        "sv.calque.forsoka_att",
        rx(W + r"försök(?:a|er|te|t)\s+att" + E),
        'Word for word from English "try to"; Swedish says "försöka" with a bare infinitive, "försöka göra".',
        "Vi försöker att skapa det.",
        OURS + " (calques.forsoka_att).",
    ),
    Feature(
        "sv.verb.forsoka_infinitive",
        rx(W + r"försök(?:a|er|te|t)\s+(?:inte\s+|också\s+|verkligen\s+|nu\s+)?(?!att(?![\w-]))\w+a" + E),
        '"Försöka" with a bare infinitive ("försöka göra"), the native Swedish form of English "try to".',
        "Låt oss försöka hindra det.",
        OURS + " (calques.forsoka_att).",
    ),
    Feature(
        "sv.calque.preposition_vilken",
        rx(
            r"(?<!fråga )(?<!frågan )(?<!undrar )(?<!veta )(?<![\w-]vet )(?<!visa )(?<!klart )(?<!beror )(?<!oavsett )(?<![\w-])(?:i|"
            r"på|av|för|med|genom|till|under|om|från|mot|enligt|inom|utan|vid|efter|över|bakom|kring|bland|"
            r"mellan|hos|åt|utanför|inför)\s+vilk(?:en|et|a)(?![\w-])(?!\s+(?:utsträckning|mån|grad|sätt|form|"
            r"omfattning|riktning|takt|anledning|skäl|syfte|grund|nivå|typ|slags|sorts|slag|del|åtgärder|"
            r"åtgärd|tidpunkt|datum|rättslig|rättsliga|kriterier|villkor|länder|land|område|områden|frågor|"
            r"fråga|medel|regler|mål|ändamål|ståndpunkt|hållning|status|roll|uppgifter|resultat|princip|"
            r"principer|lösning|metod|metoder|fall)(?![\w-]))"
        ),
        'Word for word from English "in which"; Swedish says "som ... i", "där" or "vari".',
        "Det är ett område inom vilket vi har gjort framsteg.",
        OURS + " (calques.pied_piped_relative).",
    ),
    # ---------------------------------------------------------------- by the data: connectives and commas
    Feature(
        "sv.connective.native",
        rx((
            r'(?<!^)(?<![.!?] )(?<![.!?]\" )(?<!^men )(?<!^och )(?<![.!?] men )(?<![.!?] och )(?<!^men, )(?<![.!?] men, )(?<![\w-])(?:dessutom|'
            r'därför(?!\s+att\b)|dock|därmed|således|framför\s+allt|inte\s+minst|samtidigt(?!\s+som\b)|'
            r'i\s+stället|för\s+övrigt)'
        ) + E, re.IGNORECASE | re.MULTILINE),
        'A connective adverb such as "dessutom", "därför" or "dock" inside the sentence, not at its start.',
        "Så är det dock inte.",
        OURS + " (connpunct.native_connectives), led by the hypothesis of " + UNIQUE_ITEMS
        + ". It turns around the finding of " + VOLANSKY + ", where such connectives are more common in translated English.",
    ),
    Feature(
        "sv.connective.ocksa",
        rx(W + r"(?:också)" + E),
        'The additive "också", where English has "also", "too" or "as well", or often nothing.',
        "Vi måste också tänka på miljön.",
        OURS + " (connpunct.additive_ocksa).",
    ),
    Feature(
        "sv.connective.i_synnerhet",
        rx(W + r"i\s+synnerhet" + E),
        'The phrase "i synnerhet", the dictionary match for English "in particular".',
        "Jag talar i synnerhet om Mauretanien.",
        CONNECTIVE,
    ),
    Feature(
        "sv.connective.i_sjalva_verket",
        rx(W + r"i\s+själva\s+verket" + E),
        'The phrase "i själva verket", the dictionary match for English "in fact".',
        "Det är i själva verket helt riktigt.",
        CONNECTIVE,
    ),
    Feature(
        "sv.connective.icke_desto_mindre",
        rx(W + r"icke\s+desto\s+mindre" + E),
        'The phrase "icke desto mindre", the dictionary match for English "nevertheless".',
        "Icke desto mindre röstade vi ja.",
        CONNECTIVE,
    ),
    Feature(
        "sv.connective.sammanfattningsvis",
        rx(W + r"sammanfattningsvis" + E),
        'The phrase "sammanfattningsvis", the dictionary match for English "in summary".',
        "Sammanfattningsvis är detta ett utmärkt betänkande.",
        CONNECTIVE,
    ),
    Feature(
        "sv.connective.foljaktligen",
        rx(W + r"(?:sålunda|följaktligen)" + E),
        'The word "följaktligen" or "sålunda", the dictionary match for English "consequently" or "thus".',
        "Jag kan följaktligen inte kommentera detta.",
        CONNECTIVE,
    ),
    Feature(
        "sv.connective.forst_och_framst",
        rx(W + r"först\s+och\s+främst" + E),
        'The phrase "först och främst", the dictionary match for English "first of all".',
        "Först och främst vill jag tacka er.",
        CONNECTIVE,
    ),
    Feature(
        "sv.connective.till_sist",
        rx(W + r"till\s+sist" + E),
        'The phrase "till sist", the dictionary match for English "finally".',
        "Till sist drogs texten tillbaka.",
        CONNECTIVE,
    ),
    Feature(
        "sv.connective.hur_som_helst",
        rx(W + r"(?:hur\s+som\s+helst|i\s+vilket\s+fall(?:\s+som\s+helst)?)" + E),
        'The phrase "hur som helst" or "i vilket fall", the dictionary match for English "anyway" or "in any case".',
        "Hur som helst är det en mycket oroande situation.",
        CONNECTIVE,
    ),
    Feature(
        "sv.connective.av_detta_skal",
        rx(W + (
            r"(?:av\s+detta\s+skäl|av\s+den\s+anledningen|(?:detta|det)\s+är\s+skälet(?!\s+till\s+varför))"
        ) + E),
        'The phrase "av detta skäl" or "det är skälet", the dictionary match for English "for this reason" or "this is why".',
        "Det är av detta skäl som denna dialog är så viktig.",
        CONNECTIVE,
    ),
    Feature(
        "sv.connective.i_allmanhet",
        rx(W + r"i\s+allmänhet" + E),
        'The phrase "i allmänhet", the dictionary match for English "in general".',
        "Folk i allmänhet är nöjda med beslutet.",
        CONNECTIVE,
    ),
    Feature(
        "sv.connective.med_andra_ord",
        rx(W + r"med\s+andra\s+ord" + E),
        'The phrase "med andra ord", the dictionary match for English "in other words".',
        "Det rör sig med andra ord om ren och skär propaganda.",
        CONNECTIVE,
    ),
    Feature(
        "sv.connective.mot_bakgrund_av_detta",
        rx(W + r"mot\s+bakgrund\s+av\s+detta" + E),
        'The phrase "mot bakgrund av detta", the dictionary match for English "against this background".',
        "Mot bakgrund av detta röstade vi nej.",
        CONNECTIVE,
    ),
    Feature(
        "sv.connective.no_att",
        rx(W + (
            r"(?:tror|tycker|anser|menar|hoppas|säger|vet|tänker|förmodar|antar|befarar|fruktar)(?:\s+(?:jag|"
            r"vi|ni|de|man|du|han|hon))?\s+(?:jag|vi|ni|de|man|du|han|hon|det|den|detta|dessa|denna|alla|"
            r"många|kommissionen|rådet|parlamentet)\s+(?:inte\s+)?(?:är|var|har|hade|kan|kunde|ska|skall|"
            r"skulle|blir|blev|finns|fanns|måste|bör|borde|vill|ville|gör|gjorde|går|kommer|får|fick|behöver|"
            r"står|ligger|tar|innebär|handlar|gäller|saknas|behövs)"
        ) + E),
        'A clause after "tror", "tycker", "säger" and the like with no "att": Swedish may drop it, and a '
        "translation keeps it.",
        "Jag tror det är viktigt.",
        OURS + " (connpunct.att_drop).",
    ),
    Feature(
        "sv.connective.no_som",
        rx(W + (
            r"(?:den|det|de|denna|detta|dessa|samma|alla|varje|många|några|ett|en)\s+(?:(?!(?:som|att|och|"
            r"eller|när|om|förrän|innan|eftersom|då|där|tror|tycker|anser|menar|vet|hoppas|gäller|säger|sade|"
            r"sa|är|var|har|hade|kan|vill|ska|skall|måste|bör|inte|också|nu|här|redan|bara|ju|så|tänker|"
            r"kommer|blir|finns)(?![\w-]))[a-zåäöé]+\s+)?(?!(?:som|att|och|eller|när|om|förrän|innan|eftersom|"
            r"då|där|tror|tycker|anser|menar|vet|hoppas|gäller|säger|sade|sa|är|var|har|hade|kan|vill|ska|"
            r"skall|måste|bör|inte|också|nu|här|redan|bara|ju|så|tänker|kommer|blir|"
            r"finns)(?![\w-]))[a-zåäöé]+\s+(?:jag|vi|ni|de|man|du|han|hon)\s+(?:är|var|har|hade|kan|kunde|ska|"
            r"skall|skulle|blir|blev|måste|bör|borde|vill|ville|gör|gjorde|kommer|får|fick|behöver|tar|talar|"
            r"diskuterar|ser|vet|säger|sade|sa|hört|hörde|står|lägger|lade|röstar|röstade|antar|antog|"
            r"debatterar|behandlar)"
        ) + E),
        'A relative clause with no "som", as in English "the work you have done".',
        "Det arbete ni har gjort är viktigt.",
        OURS + " (connpunct.som_drop). From the explicitation hypothesis of " + BLUM_KULKA
        + ', translationese-swe expected a translation to keep "som" more often; counted, it drops it more often.',
    ),
    Feature(
        "sv.connective.som",
        rx(W + (
            r"(?:den|det|de|denna|detta|dessa|samma|alla|varje|många|några|ett|en)\s+(?:(?!(?:som|att|och|"
            r"eller|när|om|förrän|innan|eftersom|då|där|tror|tycker|anser|menar|vet|hoppas|gäller|säger|sade|"
            r"sa|är|var|har|hade|kan|vill|ska|skall|måste|bör|inte|också|nu|här|redan|bara|ju|så|tänker|"
            r"kommer|blir|finns)(?![\w-]))[a-zåäöé]+\s+)?(?!(?:som|att|och|eller|när|om|förrän|innan|eftersom|"
            r"då|där|tror|tycker|anser|menar|vet|hoppas|gäller|säger|sade|sa|är|var|har|hade|kan|vill|ska|"
            r"skall|måste|bör|inte|också|nu|här|redan|bara|ju|så|tänker|kommer|blir|"
            r"finns)(?![\w-]))[a-zåäöé]+\s+som\s+(?:jag|vi|ni|de|man|du|han|hon)\s+(?:är|var|har|hade|kan|"
            r"kunde|ska|skall|skulle|blir|blev|måste|bör|borde|vill|ville|gör|gjorde|kommer|får|fick|behöver|"
            r"tar|talar|diskuterar|ser|vet|säger|sade|sa|hört|hörde|står|lägger|lade|röstar|röstade|antar|"
            r"antog|debatterar|behandlar)"
        ) + E),
        'A relative clause opened by "som", where English can leave out "that" or "which".',
        "Det arbete som ni har gjort är viktigt.",
        OURS + " (connpunct.som_drop). From the explicitation hypothesis of " + BLUM_KULKA
        + ', translationese-swe expected a translation to keep "som" more often; counted, it drops it more often.',
    ),
    Feature(
        "sv.start.och",
        rx(r'(?:(?<=[.!?] )|(?<=[.!?]\" )|^)Och' + E, re.MULTILINE),
        'A sentence that opens with "Och", as English opens with "And".',
        "Vi röstade. Och sedan gick vi hem.",
        "The kind of feature, the first word of a sentence, is from " + VOLANSKY + ". This word: "
        + OURS + " (connpunct.initial_och).",
    ),
    Feature(
        "sv.start.men",
        rx(r'(?:(?<=[.!?] )|(?<=[.!?]\" )|^)Men' + E, re.MULTILINE),
        'A sentence that opens with "Men", as English opens with "But".',
        "Vi röstade. Men det hjälpte inte.",
        "The kind of feature, the first word of a sentence, is from " + VOLANSKY + ', who find "But" more '
        "often at the start in original English. This word, leaning the other way: " + OURS
        + " (connpunct.initial_men).",
    ),
    Feature(
        "sv.start.adverb_comma",
        rx(
            r'(?:(?<=[.!?] )|(?<=[.!?]\" )|^)(?:enligt\s+min\s+uppfattning|sammanfattningsvis|'
            r'i\s+detta\s+sammanhang|icke\s+desto\s+mindre|enligt\s+min\s+mening|först\s+och\s+främst|'
            r'i\s+själva\s+verket|avslutningsvis|för\s+det\s+första|för\s+det\s+tredje|för\s+det\s+fjärde|'
            r'för\s+närvarande|för\s+det\s+andra|med\s+andra\s+ord|å\s+andra\s+sidan|hur\s+som\s+helst|'
            r'i\s+vilket\s+fall|uppenbarligen|på\s+samma\s+sätt|följaktligen|naturligtvis|framför\s+allt|'
            r'lyckligtvis|självfallet|å\s+ena\s+sidan|trots\s+detta|i\s+synnerhet|i\s+praktiken|i\s+allmänhet|'
            r'personligen|emellertid|självklart|egentligen|trots\s+allt|för\s+övrigt|slutligen|verkligen|'
            r'samtidigt|trots\s+det|till\s+sist|till\s+slut|i\s+stället|i\s+så\s+fall|kort\s+sagt|dessvärre|'
            r'dessutom|givetvis|faktiskt|tidigare|därefter|således|nyligen|därför|vidare|alltså|därmed|tyvärr|'
            r'kanske|först|sedan|i\s+dag|också|dock|idag|även|ändå|här|men|nu|då|så)\s*,'
        , re.IGNORECASE | re.MULTILINE),
        "A comma after an opening adverb, as in English; Swedish goes straight on to the verb.",
        "Dessutom, vi måste se till att detta genomförs.",
        OURS + " (connpunct.initial_adverbial_comma).",
    ),
    Feature(
        "sv.start.adverb_no_comma",
        rx(
            r'(?:(?<=[.!?] )|(?<=[.!?]\" )|^)(?:enligt\s+min\s+uppfattning|sammanfattningsvis|'
            r'i\s+detta\s+sammanhang|icke\s+desto\s+mindre|enligt\s+min\s+mening|först\s+och\s+främst|'
            r'i\s+själva\s+verket|avslutningsvis|för\s+det\s+första|för\s+det\s+tredje|för\s+det\s+fjärde|'
            r'för\s+närvarande|för\s+det\s+andra|med\s+andra\s+ord|å\s+andra\s+sidan|hur\s+som\s+helst|'
            r'i\s+vilket\s+fall|uppenbarligen|på\s+samma\s+sätt|följaktligen|naturligtvis|framför\s+allt|'
            r'lyckligtvis|självfallet|å\s+ena\s+sidan|trots\s+detta|i\s+synnerhet|i\s+praktiken|i\s+allmänhet|'
            r'personligen|emellertid|självklart|egentligen|trots\s+allt|för\s+övrigt|slutligen|verkligen|'
            r'samtidigt|trots\s+det|till\s+sist|till\s+slut|i\s+stället|i\s+så\s+fall|kort\s+sagt|dessvärre|'
            r'dessutom|givetvis|faktiskt|tidigare|därefter|således|nyligen|därför|vidare|alltså|därmed|tyvärr|'
            r'kanske|först|sedan|i\s+dag|också|dock|idag|även|ändå|här|men|nu|då|så)(?=\s+[^\s,])'
        , re.IGNORECASE | re.MULTILINE),
        'An opening adverb with no comma after it, as Swedish writes it; English often sets it off with a comma.',
        "Därför anser jag att vi ska rösta nej.",
        OURS + " (connpunct.initial_adverbial_comma).",
    ),
    Feature(
        "sv.punct.no_comma_before_clause",
        rx(W + (
            r"(?!(?:och|men|eller|särskilt|just|bara|inte|helt|främst|delvis|även|också|framför|dels|allt|"
            r"enbart|endast|mest|minst|både|i|på|av|om|för|med|till|från|genom|enligt|under|över|vid|mot|"
            r"oavsett|utan|efter|inom|hur|vad|som|att|nämligen|alltså|då|så)(?![\w-]))[a-zåäö]+\s+(?:eftersom|"
            r"medan|men\s+(?:det|jag|vi|ni|de|man|den|detta|han|hon|dessa|denna)|vilket\s+(?:innebär|betyder|"
            r"gör|är|var|har|skulle|kan|kommer|leder|visar|också|inte|enligt|jag|vi))"
        ) + E),
        'No comma before a clause opened by "men", "eftersom", "medan" or "vilket"; English often has none there.',
        "Det är sant men det är faktiskt mer än så.",
        "The kind of feature, commas, is from " + VOLANSKY + ". This rule: " + OURS + " (connpunct.clause_comma_omission).",
    ),
    Feature(
        "sv.punct.comma_before_clause",
        rx((
            r",\s+(?:eftersom|medan|men\s+(?:det|jag|vi|ni|de|man|den|detta|han|hon|dessa|denna)|"
            r"vilket\s+(?:innebär|betyder|gör|är|var|har|skulle|kan|kommer|leder|visar|också|inte|enligt|jag|"
            r"vi))"
        ) + E),
        'A comma before a clause opened by "men", "eftersom", "medan" or "vilket", as the Swedish norm asks.',
        "Detta är bra, men det räcker inte.",
        "The kind of feature, commas, is from " + VOLANSKY + ". This rule: " + OURS + " (connpunct.clause_comma_omission).",
    ),
    Feature(
        "sv.punct.parens",
        rx(
            r"(?<!rådet )(?<!rådets )\((?![^()]*[\d/])(?!utskottet)(?!(?:eg|eeg|euratom|eksg|cns|cod|avc|syn|"
            r"ini|cos|ack|bud|delvis|ppe-de|ppe|pse|eldr|elr|gue/ngl|uen|edd|tdi|ni|"
            r"verts/ale)\))[^()]{2,120}\)"
        , re.IGNORECASE | re.MULTILINE),
        'A gloss in parentheses that explains a word or spells out a name.',
        "Vi behöver en ny myndighet (en tillsynsmyndighet) för detta.",
        "Parentheses as a feature are from " + VOLANSKY + ", where they are more common in translated English. "
        "The exclusions of codes and party groups: " + OURS + " (connpunct.explanatory_parens).",
    ),
]
