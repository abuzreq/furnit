"""Read a search request: what is asked for, what is ruled out, and what kind of question it is.

Rules only, no language model. Everything read here is shown to the visitor as a removable
label, so a wrong reading is visible and can be undone.
"""
import difflib
import re
from dataclasses import dataclass, field

# key: (label, words in the request, words in the listing, catalogue types it can be)
KINDS = {
    "coffee_table": ("Coffee tables", r"coffee tables?|cocktail tables?", r"coffee table|cocktail table", ("tables",)),
    "nightstand": ("Nightstands", r"night ?stands?|bedside (?:tables?|cabinets?)|night tables?", r"night ?stand|bedside", None),
    "console_table": ("Console tables", r"console tables?|consoles?|sofa tables?|entry(?:way)? tables?|hall(?:way)? tables?", r"console|sofa table|entryway table", ("tables", "storage", "desks")),
    "dining_table": ("Dining tables", r"dining tables?|kitchen tables?|dinner tables?", r"dining (?:room )?table|kitchen (?:dining )?table|dining kitchen table|expandable table|extendable table", ("tables",)),
    "side_table": ("Side tables", r"side tables?|end tables?|accent tables?|occasional tables?", r"side table|end table|accent table|side end table|nesting table", ("tables",)),
    "office_chair": ("Office chairs", r"(?:office|desk|task|work|computer|swivel desk) chairs?|chairs? for (?:my |a |the )?(?:desk|office)", r"(?:office|desk|task|computer|executive|gaming)[\w ,-]*chair", ("chairs",)),
    "dining_chair": ("Dining chairs", r"(?:dining|kitchen|dinner) chairs?", r"(?:dining|kitchen)[\w -]*chair|side chair|chairs?,? dining", ("chairs",)),
    "recliner": ("Recliners", r"recliners?|reclining (?:chairs?|armchairs?|sofas?)", r"recliner|reclining", ("chairs", "sofas")),
    "rocking_chair": ("Rocking chairs", r"rocking chairs?|rockers?|gliders?", r"rocking|rocker|glider", ("chairs",)),
    "armchair": ("Armchairs", r"arm ?chairs?|accent chairs?|lounge chairs?|easy chairs?|club chairs?|reading chairs?|wing(?:back)? chairs?", r"arm ?chair|accent|lounge chair|club chair|living room chair|wingback|oversized[\w ]*chair|swivel chair", ("chairs",)),
    "sectional": ("Sectional sofas", r"sectionals?(?: sofas?| couch(?:es)?)?|(?:corner|l[- ]shaped?) (?:sofas?|couch(?:es)?)", r"sectional|l-shape|corner sofa|chaise sofa|sofa[- ]chaise", ("sofas",)),
    "sofa_bed": ("Sofa beds", r"sofa ?beds?|sleeper sofas?|sleepers?|pull[- ]?out (?:sofas?|couch(?:es)?|beds?)|futons?|day ?beds?", r"sofa ?bed|sleeper|futon|day ?bed|pull-?out|convertible", ("sofas", "beds")),
    "loveseat": ("Loveseats", r"love ?seats?|(?:two|2)[- ]seat(?:er)?s?(?: sofas?| couch(?:es)?)?", r"love ?seat|2[- ]seat|two[- ]seat", ("sofas",)),
    "three_seater": ("Three-seat sofas", r"(?:three|3)[- ]seat(?:er)?s?(?: sofas?| couch(?:es)?)?", r"3[- ]seat|three[- ]seat", ("sofas",)),
    "chaise": ("Chaises", r"chaises?(?: longues?| lounges?)?", r"chaise", ("chairs", "sofas")),
    "bar_stool": ("Bar and counter stools", r"(?:bar|counter|kitchen|island)[- ]?(?:height )?stools?|barstools?|bar chairs?", r"bar ?stool|counter[- ]?(?:height)?[\w -]*stool|bar[\w -]*stool|counter|bar height", ("stools", "chairs")),
    "ottoman": ("Ottomans and poufs", r"ottomans?|pou(?:f|ffe)s?|foot ?(?:stools?|rests?)|hassocks?", r"ottoman|pouf|foot ?stool", ("stools",)),
    "bench": ("Benches", r"bench(?:es)?", r"bench", ("stools", "chairs", "storage", "sofas", "tables")),
    "bookcase": ("Bookcases and shelves", r"book ?(?:cases?|shel(?:f|ves))|shelving(?: units?)?|shel(?:f|ves)|[ée]tag[eè]res?", r"book ?case|book ?shel|shel(?:f|ves|ving)|etagere", ("storage",)),
    "tv_stand": ("TV stands", r"(?:tv|television|media) (?:stands?|units?|consoles?|cabinets?|tables?)", r"\btv\b|media|television|entertainment", ("storage", "tables")),
    "dresser": ("Dressers", r"dressers?|chests? of drawers|drawer chests?", r"dresser|chest of drawers|\d[- ]drawer chest|chest", ("storage",)),
    "sideboard": ("Sideboards", r"sideboards?|buffets?|credenzas?", r"sideboard|buffet|credenza", ("storage", "tables")),
    "wardrobe": ("Wardrobes", r"wardrobes?|armoires?|closets?", r"wardrobe|armoire", ("storage",)),
    "cabinet": ("Cabinets", r"cabinets?|cupboards?", r"cabinet|cupboard|sideboard", ("storage",)),
    "headboard": ("Headboards", r"headboards?", r"headboard", ("beds",)),
    "bunk": ("Bunk beds", r"bunk ?beds?", r"bunk", ("beds",)),
}
TYPES = {
    "sofas": ("Sofas", r"sofas?|couch(?:es)?|settees?"), "chairs": ("Chairs", r"chairs?"), "tables": ("Tables", r"tables?"),
    "desks": ("Desks", r"desks?|workstations?|writing tables?"), "beds": ("Beds", r"beds?(?: ?frames?)?|bedsteads?"),
    "stools": ("Stools and benches", r"stools?"), "storage": ("Storage", r"storage (?:units?|furniture|pieces?)|^\s*storage\s*$"),
}
# word pattern: (label, catalogue colour groups)
COLOURS = [
    (r"off[- ]?white|ivory|cream|beige|ecru|oatmeal|sand|linen[- ]colou?red|natural linen", "Cream or beige", ("cream",)),
    (r"white", "White", ("white",)), (r"charcoal|dark gr[ae]y", "Charcoal", ("grey", "black")),
    (r"gr[ae]y|slate|silver[- ]grey", "Grey", ("grey",)), (r"black|ebony", "Black", ("black",)),
    (r"navy|dark blue|midnight blue", "Navy", ("blue",)), (r"teal|turquoise|aqua", "Teal", ("blue", "green")),
    (r"blue|denim|cobalt|indigo", "Blue", ("blue",)), (r"green|olive|sage|emerald|forest green|moss", "Green", ("green",)),
    (r"red|burgundy|crimson|maroon", "Red", ("red",)), (r"pink|blush|rose", "Pink", ("pink",)),
    (r"yellow|mustard|ochre", "Yellow", ("yellow",)), (r"orange|rust|terracotta|coral", "Orange or rust", ("orange", "red")),
    (r"purple|plum|lilac|lavender|aubergine|violet", "Purple", ("purple",)),
    (r"brown|tan|cognac|camel|chocolate|caramel|chestnut|espresso", "Brown", ("brown",)),
    (r"gold(?:en)?|brass|bronze|copper|silver|chrome", None, ("metal",)),
]
MATERIALS = [
    (r"(?:genuine |real |full[- ]grain |top[- ]grain )?leather|suede", "Leather", ("leather",), r"leather|suede"),
    (r"velvet", "Velvet", ("velvet",), r"velvet"),
    (r"rattan|wicker|cane|woven cane", "Rattan or wicker", ("rattan",), r"rattan|wicker|cane\b"),
    (r"marble|travertine|granite|stone(?! (?:&|and) beam)", None, ("stone",), None),
    (r"oak|walnut|acacia|mango wood|pine|beech|teak|birch|ash wood|mahogany|bamboo|maple|poplar|cherry wood", None, (), None),
    (r"wood(?:en)?|timber", "Wood", ("wood",), r"wood|timber|oak|walnut|acacia|pine|beech|teak|birch|bamboo"),
    (r"glass", "Glass", ("glass",), r"glass"),
    (r"metal(?:lic)?|steel|iron|alumini?um", "Metal", ("metal",), r"metal|steel|iron|alumin"),
    (r"linen|boucl[eé]|cotton|wool|tweed|chenille|microfib(?:er|re)", None, (), None),
    (r"fabric|upholstered|cloth", "Fabric", ("fabric", "velvet"), r"fabric|upholster|polyester|linen|cotton|velvet|tweed|chenille"),
    (r"plastic|acrylic", "Plastic", ("plastic",), r"plastic|acrylic|polypropylene"),
]
FEATURES = [
    ("Swivels", r"swivel(?:s|ling|ing)?|rotat(?:es|ing)|spins?", r"swivel|360"),
    ("With drawers", r"(?:with |has )?(?:\w+ )?drawers?", r"drawer"),
    ("With storage", r"(?:with |has |hidden |extra )*storage", r"storage|drawer|shelf|shelves|lift[- ]?top"),
    ("Extends", r"extend(?:s|able|ing)|expand(?:s|able|ing)", r"extend|expand|extra leaf|extension"),
    ("Folds", r"fold(?:s|able|ing)(?: up| away)?|collapsible", r"fold(?:s|able|ing)|collapsible"),
    ("On wheels", r"(?:on |with )?(?:wheels|castors|casters)|rolling|movable", r"wheel|cast[eo]r|rolling"),
    ("Tufted", r"(?:button[- ])?tufted|tufting|buttoned", r"tuft|button"),
    ("Nailhead trim", r"nail ?heads?(?: trim)?|studded", r"nail ?head|stud"),
    ("Adjustable", r"adjustable(?: height)?|height[- ]adjustable", r"adjustable|adjusts|gas lift"),
    ("Outdoor", r"outdoors?|patio|garden|weather ?proof|balcony|terrace|poolside", r"outdoor|patio|garden|all-weather|weather-resistant"),
    ("Armless", r"armless|(?:without|no) arms?(?: ?rests?)?", r"armless|without arms|no arms"),
    ("With arms", r"with arms?(?: ?rests?)?", r"with arms|arm ?rest|armchair|arm chair|arms"),
    ("High back", r"high[- ]?back(?:ed)?", r"high[- ]?back|tall back|wingback"),
    ("Nesting", r"nest(?:ing|ed)|nest of", r"nesting|nest of"),
    ("Stackable", r"stack(?:able|ing|s)", r"stack"),
    ("Has a footrest", r"(?:with a |with |has a )foot ?rests?", r"foot ?rest|foot ?rail"),
    ("Removable covers or cushions", r"removable (?:covers?|cushions?)|washable(?: covers?)?", r"removable|washable|zip"),
    ("Easy to assemble", r"(?:easy|quick|simple|no|minimal|little) (?:to assemble|assembly)|easily assembled|fully assembled|pre-?assembled", r"no assembly|fully assembled|easy assembly|simple assembly|assembl\w+ in (?:5|10|15|20|30)|quick assembly|(?:15|20|30) minutes or less"),
    ("Adjustable shelves", r"adjustable shel(?:f|ves)", r"adjustable shel"),
    ("King size", r"king(?:[- ]size)?(?! street)", r"\bking\b"), ("Queen size", r"queen(?:[- ]size)?", r"\bqueen\b"),
    ("Pair or set", r"(?:a )?(?:set|pair) of (?:two|2|three|3|four|4)?|(?:2|two)[- ]pack", r"set of|pair|\b\d[- ]pack|2pk"),
    ("Round", r"round|circular", r"\bround\b|circular"), ("Square", r"square", r"\bsquare\b"), ("Oval", r"oval", r"\boval\b"),
]
SETTING = (r"\b(?:for|in|to go in|beside|next to|near|by)\s+(?:my |a |an |the |our |your )*(?:\w+ ){0,2}?"
           r"(?:corner|nook|room|bedroom|kitchen|hall|hallway|entryway|office|study|loft|flat|apartment|house|home|space|studio|lobby|cafe|restaurant|hotel|client|project)\b")
NOT_SOLD = r"lamps?|lights?|lighting|rugs?|carpets?|mirrors?|curtains?|cushions?|pillows?|mattress(?:es)?|vases?|paintings?|artwork|tiles?|wallpaper|chandeliers?|sconces?"
ATTR = {"width": r"wide|width|long|length|across|wider|longer|narrower", "depth": r"deep|depth|deeper|shallower", "height": r"tall|high|height|taller|higher|shorter|lower"}
UNIT = r"(cm|centimet(?:er|re)s?|mm|m|met(?:er|re)s?|in|inch(?:es)?|\"|″|ft|feet|foot|'|′)(?![a-z])"
NUM = r"(\d+(?:[.,]\d+)?)"
MAX = r"under|below|less than|up to|at most|max(?:imum)?(?: of)?|no (?:more|wider|longer|taller|higher|deeper|bigger|larger) than|not (?:more|wider|longer|taller|higher|deeper) than|(?:narrower|shorter|smaller|lower|shallower) than|within|fits?(?: \w+){0,4}?|to fit(?: \w+){0,4}?|<"
MIN = r"over|above|more than|at least|min(?:imum)?(?: of)?|(?:wider|longer|taller|higher|deeper|bigger|larger) than|from|>"
SUPERLATIVE = {
    "widest": ("width", 1), "longest": ("width", 1), "largest": ("width", 1), "biggest": ("width", 1), "narrowest": ("width", -1), "smallest": ("width", -1),
    "tallest": ("height", 1), "highest": ("height", 1), "lowest": ("height", -1), "shortest": ("height", -1), "deepest": ("depth", 1), "shallowest": ("depth", -1),
}
ASK = {
    "width": r"how (?:wide|long)|what(?:'s| is| are) the (?:width|length)", "depth": r"how deep|what(?:'s| is| are) the depth",
    "height": r"how (?:tall|high)|what(?:'s| is| are) the height", "seat_height": r"(?:how high|what)[\w' ]* seat(?: height)?",
    "size": r"how (?:big|large)|what (?:size|are the (?:dimensions|measurements))|dimensions of|measurements of",
    "material": r"what (?:material|fabric)|what(?:'s| is| are)[\w ]+ made (?:of|from|out of)|which material",
    "colour": r"what colou?rs?|which colou?rs?|come in", "brand": r"who makes|what brand|which brand|who(?:'s| is) the maker",
    "count": r"how many", "exists": r"do you (?:have|sell|stock|carry)|have you got|is there|are there|any chance",
}
FILLER = (r"^(?:hi|hello|hey|please)[, ]+|\b(?:i(?:'m| am) (?:looking for|after|searching for)|i (?:want|need|would like|'d like)|can you (?:find|show)(?: me)?|"
          r"show me|find me|looking for|do you (?:have|sell|stock|carry)|have you got|is there|are there|which|what|whats|how many|please|you have|you list|any|some|"
          r"are|is|the|there|a|an|that|for me|in stock)\b|\?")


# every word the rules themselves mention is spelled right by definition
RULE_WORDS = set(re.findall(r"[a-z]{4,}", " ".join(
    [rx for _, rx, _, _ in KINDS.values()] + [rx for _, rx in TYPES.values()] + [c[0] for c in COLOURS] + [m[0] for m in MATERIALS]
    + [f[1] for f in FEATURES] + [NOT_SOLD, MAX, MIN, FILLER] + list(ATTR.values()) + list(ASK.values()) + list(SUPERLATIVE))))


@dataclass
class Wish:
    """One thing read from the request. `test(engine)` gives +1 listed, 0 unknown, -1 contradicted, per piece."""
    key: str
    label: str
    group: str                       # type, kind, brand, size, colour, material, feature, without
    firm: bool = False
    data: dict = field(default_factory=dict)


@dataclass
class Request:
    text: str = ""
    wishes: list = field(default_factory=list)
    ask: str = ""
    superlative: tuple = ()
    looks: str = ""                  # what is left for the image and text models
    words: str = ""                  # what is left for keyword matching: no setting, no exclusions
    rest: list = field(default_factory=list)      # words no rule used
    not_sold: bool = False


def _cm(value, unit):
    v = float(value.replace(",", "."))
    unit = unit or "cm"
    if unit.startswith("mm"):
        return v / 10
    if unit in ("m",) or unit.startswith("met"):
        return v * 100
    if unit in ('"', "″") or unit.startswith("in"):
        return v * 2.54
    if unit in ("'", "′") or unit.startswith("f"):
        return v * 30.48
    return v


def _slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _vocabulary(brands):
    words = set("sofa couch chair table desk stool bench ottoman dresser cabinet bookcase nightstand velvet leather walnut rattan wicker marble "
                "linen fabric metal glass swivel drawers storage outdoor tufted recliner sectional loveseat armchair headboard sideboard wardrobe "
                "yellow orange purple green white black brown cream beige under narrow".split())
    for b in brands:
        words.update(w for w in re.findall(r"[a-z]+", b.lower()) if len(w) > 4)
    return words


def fix_spelling(text, brands, known):
    """Correct near misses of words the rules use, and only when the shop's listings never contain the word."""
    vocabulary = _vocabulary(brands)

    def fix(m):
        w = m.group(0)
        if len(w) < 4 or w in vocabulary or w in known or w in RULE_WORDS:
            return w
        close = difflib.get_close_matches(w, vocabulary, 1, 0.88 if len(w) == 4 else 0.8)
        return close[0] if close else w
    return re.sub(r"[a-z]+", fix, text)


def _size_wishes(t):
    """Sizes, most specific form first. Returns wishes and the text without them."""
    out = []

    def attribute(around):
        if re.search(r"seat[- ]height|seat (?:is |that is )?\w* ?high", around):
            return "seat_height"
        for key, words in ATTR.items():
            if re.search(rf"\b(?:{words})\b", around):
                return key
        return "width"

    def add(m, low, high):
        # the measure is usually named just after the number, otherwise just before it
        after, before = t[m.end():m.end() + 14], t[max(0, m.start() - 22):m.start()]
        own = m.group(0)
        near = re.search(rf"\b(?:{'|'.join(ATTR.values())})\W+(?:\w+\W+)?$", before)     # only the word or two just before
        head = re.match(rf"\s*(?:{'|'.join(ATTR.values())})\b", after)
        attr = attribute(own) if attribute(own) != "width" or re.search(ATTR["width"], own) else attribute(head.group(0) if head else near.group(0) if near else "")
        if re.search(r"seat[- ]height", before + own + after):
            attr = "seat_height"
        noun = {"width": "wide", "depth": "deep", "height": "high", "seat_height": "seat height"}[attr]
        num = lambda v: f"{v:.0f}"
        label = (f"{num(low)} to {num(high)} cm {noun}" if low and high else f"Up to {num(high)} cm {noun}" if high else f"At least {num(low)} cm {noun}")
        out.append(Wish(f"size-{attr}-{num(low or 0)}-{num(high or 0)}", label, "size", True, {"attr": attr, "low": low, "high": high}))

    lead = rf"(?:(?:{'|'.join(ATTR.values())}|seat height)\s*(?:of|is|:)?\s*)?"
    tail = rf"(?:\s*(?:{'|'.join(ATTR.values())})\b)?"
    forms = [
        (rf"{lead}(?:between\s*)?{NUM}\s*(?:{UNIT})?\s*(?:-|–|to|and)\s*{NUM}\s*{UNIT}{tail}", lambda m: (_cm(m[1], m[2] or m[4]), _cm(m[3], m[4]))),
        (rf"{lead}(?:{MAX})\s*(?:a |an |the )?{NUM}\s*{UNIT}{tail}", lambda m: (None, _cm(m[1], m[2]))),
        (rf"{lead}(?:{MIN})\s*{NUM}\s*{UNIT}{tail}", lambda m: (_cm(m[1], m[2]), None)),
        (rf"{lead}(?:(?:around|about|approximately|roughly|circa|~)\s*)?{NUM}\s*{UNIT}{tail}", lambda m: (_cm(m[1], m[2]) * 0.93, _cm(m[1], m[2]) * 1.07)),
    ]
    for rx, read in forms:
        while True:
            m = re.search(rx, t)
            if not m:
                break
            low, high = read(m)
            if low and high and low > high:
                low, high = high, low
            add(m, low, high)
            t = t[:m.start()] + " " + t[m.end():]
    return out, t


def read(text, brands=(), known=frozenset()):
    r = Request(text=text)
    t = " " + re.sub(r"\s+", " ", text.lower().replace("’", "'").replace("“", '"').replace("”", '"')).strip(" .!") + " "
    t = fix_spelling(t, brands, known)
    r.not_sold = bool(re.search(rf"^\W*(?:a |an |the |some )?(?:[\w-]+ ){{0,2}}(?:{NOT_SOLD})\W*$", t))
    for key, rx in ASK.items():
        if re.search(rf"\b(?:{rx})\b", t):
            r.ask = key
            break
    sizes, t = _size_wishes(t)
    r.wishes += sizes
    m = re.search(rf"\b({'|'.join(SUPERLATIVE)})\b", t)
    if m:
        r.superlative = SUPERLATIVE[m[1]]
        t = t.replace(m[1], " ", 1)

    # exclusions: "not leather", "no drawers", "without arms", "anything but grey"
    looks = t
    neg = re.compile(r"\b(?:(?:that |which )?(?:isn't|isnt|aren't|arent|is not|are not)|but not|not|no|without|except(?: for)?|non[- ]|avoid|anything but|other than|excluding|don't want|do not want|hate)\s+(?:any |too |in |made of |a |an )*"
                     r"((?:[\w&]+)(?:(?: or |, | and |/)(?:[\w&]+))*)")
    for m in list(neg.finditer(t)):
        found = []
        for word in re.split(r" or |, | and |/", m[1]):
            if re.fullmatch(r"arms?|armrests?", word):
                r.wishes.append(Wish("armless", "Armless", "feature", False, {"rx": r"armless|without arms|no arms"}))
                found.append(word)
                continue
            hit = _exclusion(word, brands)
            if hit:
                r.wishes.append(hit)
                found.append(word)
        if found:
            t = t.replace(m[0], " ", 1)
            looks = looks.replace(m[0], " ", 1)

    for b in sorted(brands, key=len, reverse=True):
        rx = re.escape(b.lower()).replace(r"\&", "(?:&|and)").replace(r"\ ", r"\s*")
        # a brand that is also an ordinary word needs a cue
        cue = r"(?:by|from|brand)\s+" if b.lower() in ("rivet",) and re.search(r"rivets", t) else ""
        if re.search(rf"\b{cue}{rx}\b", t):
            r.wishes.append(Wish("brand-" + _slug(b), b, "brand", True, {"brand": b}))
            t = re.sub(rf"\b(?:(?:by|from|made by)\s+)?{rx}(?:'s)?\b", " ", t)
            break

    kinds = []
    for key, (label, rx, doc, types) in KINDS.items():
        m = re.search(rf"(?<![\w-])(?:{rx})(?![\w-])", t)
        if m:
            kinds.append(Wish("kind-" + key, label, "kind", False, {"rx": doc, "types": types}))
            t = t[:m.start()] + " " + t[m.end():]
    if len(kinds) > 1:              # "sofa or bench": any of them will do
        kinds = [Wish("kind-" + "-".join(k.key[5:] for k in kinds), " or ".join(k.label for k in kinds), "kind", False,
                      {"rx": "|".join(k.data["rx"] for k in kinds),
                       "types": None if any(k.data["types"] is None for k in kinds) else tuple({x for k in kinds for x in k.data["types"]})})]
    for key, (label, rx) in TYPES.items():      # "a bench or a sofa": a plain type beside a kind
        m = kinds and re.search(rf"\b(?:or|and|/)\s+(?:a |an )?(?:{rx})\b|\b(?:{rx})\s+(?:or|and|/)(?=\s)", t)
        if m:
            k = kinds[0]
            k.key, k.label = f"{k.key}-{key}", f"{k.label} or {label.lower()}"
            k.data["any_types"] = k.data.get("any_types", ()) + (key,)
            t = t[:m.start()] + " " + t[m.end():]
    r.wishes += kinds
    if not kinds:
        found = []
        for key, (label, rx) in TYPES.items():
            # "a chair for my desk", "a table next to the sofa": what follows a preposition is the setting, not the piece
            for m in re.finditer(rf"(?<![\w-])(?:{rx})(?![\w-])", t):
                if not re.search(r"\b(?:for|beside|behind|under|next to|near|with|match(?:es|ing)?|goes with|by)\s+(?:my |a |an |the |our )?(?:\w+ )?$", t[:m.start()]):
                    found.append((key, label))
                    break
        if found:
            r.wishes.append(Wish("type-" + "-".join(k for k, _ in found), " or ".join(l for _, l in found), "type", True, {"types": tuple(k for k, _ in found)}))
            for key, _ in found:
                t = re.sub(rf"(?<![\w-])(?:{TYPES[key][1]})(?![\w-])", " ", t, count=1)

    for label, rx, doc in FEATURES:
        m = re.search(rf"(?<![\w-])(?:{rx})(?![\w-])", t)
        if m:
            r.wishes.append(Wish("feature-" + _slug(label), label, "feature", False, {"rx": doc}))
            t = t[:m.start()] + " " + t[m.end():]
    for rx, label, groups in COLOURS:
        m = re.search(rf"(?<![\w-])(?:{rx})(?![\w-])", t)
        if m:
            r.wishes.append(Wish("colour-" + _slug(m[0]), label or m[0].capitalize(), "colour", False, {"word": m[0].strip(), "groups": groups}))
            t = t[:m.start()] + " " + t[m.end():]
    for rx, label, groups, doc in MATERIALS:
        m = re.search(rf"(?<![\w-])(?:{rx})(?![\w-])", t)
        if m:
            word = m[0].strip()
            r.wishes.append(Wish("material-" + _slug(word), label or word.capitalize(), "material", False,
                                 {"groups": groups, "rx": doc or re.escape(word), "real": bool(re.match(r"genuine|real|full|top", word))}))
            t = t[:m.start()] + " " + t[m.end():]

    looks = re.sub(FILLER, " ", looks)
    if r.ask:
        looks = re.sub("|".join(ASK.values()), " ", looks)
    r.looks = re.sub(r"\s+", " ", looks).strip(" ,.-") or " ".join(w.label.lower() for w in r.wishes if w.group != "size")
    r.words = re.sub(r"\s+", " ", re.sub(SETTING, " ", looks)).strip(" ,.-")
    r.rest = [w for w in re.findall(r"[a-z]{3,}", re.sub(FILLER, " ", re.sub(SETTING, " ", t))) if w not in
              ("with", "and", "for", "from", "that", "this", "have", "has", "but", "piece", "pieces", "something", "made", "come", "does", "colour", "color", "colors",
               "colours", "how", "wide", "tall", "high", "deep", "who", "makes", "size", "seat", "height", "width", "one", "get", "got", "you", "your", "very")]
    return r


def _exclusion(word, brands):
    for rx, label, groups in COLOURS:
        if re.fullmatch(rx, word):
            return Wish("without-" + _slug(word), f"Not {word}", "without", True, {"kind": "colour", "word": word, "groups": groups})
    for rx, label, groups, doc in MATERIALS:
        if re.fullmatch(rx, word):
            return Wish("without-" + _slug(word), f"No {word}", "without", True, {"kind": "material", "groups": groups, "rx": doc or re.escape(word)})
    for label, rx, doc in FEATURES:
        if re.fullmatch(rx, word):
            return Wish("without-" + _slug(word), f"No {word}", "without", True, {"kind": "feature", "rx": doc})
    for b in brands:
        if word == b.lower():
            return Wish("without-" + _slug(b), f"Not {b}", "without", True, {"kind": "brand", "brand": b})
    return None
