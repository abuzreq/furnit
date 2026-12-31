"""data/raw listings -> data/catalogue.json (+ data/cache/images.json: id -> ABO image path)."""
import collections
import csv
import gzip
import json
import re

from common import CACHE, DATA, RAW

TYPES = {
    "CHAIR": "chairs", "BEAN_BAG_CHAIR": "chairs", "SOFA": "sofas", "TABLE": "tables",
    "OTTOMAN": "stools", "STOOL_SEATING": "stools", "BENCH": "stools",
    "SHELF": "storage", "CABINET": "storage", "DRESSER": "storage", "AV_FURNITURE": "storage",
    "BED": "beds", "BED_FRAME": "beds", "HEADBOARD": "beds", "DESK": "desks", "FURNITURE": "other",
}
NOT_FURNITURE = re.compile(
    r"slip ?covers?\b|\b(chair|sofa|seat|cushion|couch|furniture|bag|ottoman|recliner|loveseat) covers?\b"
    r"|without beans|mattress(?!.*\b(frame|bed)\b)|box spring|foundation\b|replacement|connector|protector"
    r"|table ?cloth|\bcasters?\b|\bwheels for\b|\b(furniture|chair|table|sofa|bed) (legs?|feet|pads?)\b"
    r"|\bbrackets?\b|\bhardware\b|\bwall clock\b|\bcurtain|\bpillow\b|storage cubes?\b|\bbean refill"
    r"|\bchair mat\b|\bpet\b|\bdog\b|\bcat (bed|tree)\b|\bcushion\b$|\bhandles?\b|\bknobs?\b"
    r"|\bswatch\b|\bcushions\s*$|\b(chair|seat|bench) cushions?\b", re.I)
STYLE_WORDS = re.compile(
    r"\b(mid[- ]?century( modern)?|modern|contemporary|rustic|industrial|transitional|traditional|farm ?house|"
    r"scandinavian|scandi|glam|classic|vintage|retro|coastal|minimalist|minimalistic|boho|bohemian|urban|"
    r"country|shabby chic|art deco)\b([- ](style|inspired|design)d?)?", re.I)
MARKETING = re.compile(
    r"\(renewed\)|amazon brand\s*[-–—:|]*\s*|\b(premium|stylish|elegant|beautiful|luxurious|luxury|deluxe|"
    r"high[- ]quality|heavy[- ]duty|easy[- ]assembly|tool[- ]free( assembly)?|new)\b", re.I)

COLOUR_WORDS = [
    ("multi", r"multi|assorted|rainbow"),
    ("cream", r"off[- ]?white|cream|beige|ivory|linen|oatmeal|sand|taupe|ecru|champagne|flax|hemp|wheat|bone|buff|khaki|latte|mushroom|almond|vanilla|straw|dune|parchment|biscuit|birch white|natural linen"),
    ("white", r"white|snow|blanc|frost|alabaster|chalk|pearl"),
    ("grey", r"gr[ae]y|charcoal|slate|graphite|smoke|pewter|fog|ash|anthracite|steel|stone|dove|gunmetal|cement|concrete|titanium|eclipse storm|storm"),
    ("black", r"black|ebony|onyx|jet|noir"),
    ("wood", r"wood(en)?|oak|walnut|pine|wenge|teak|acacia|maple|cherry|birch|mahogany|sheesham|beech|hickory|elm|mango|sonoma|timber|bamboo|honey"),
    ("brown", r"brown|espresso|chocolate|cocoa|coffee|tan|cognac|chestnut|mocha|camel|caramel|saddle|tobacco|java|sable|umber|hazelnut|mink|kona|russet|toffee|walrus|chestnut"),
    ("metal", r"chrome|brass|gold(en)?|silver|bronze|copper|nickel|metal(lic)?"),
    ("blue", r"blue|navy|teal|turquoise|aqua|indigo|denim|cobalt|azure|sapphire|ocean|cyan|petrol"),
    ("green", r"green|olive|sage|emerald|mint|forest|moss|lime|hunter|seafoam"),
    ("red", r"red|burgundy|wine|crimson|maroon|rust|brick|berry|scarlet|merlot|ruby"),
    ("pink", r"pink|blush|rose|fuchsia|magenta|coral|salmon"),
    ("yellow", r"yellow|mustard|lemon|ochre|citron"),
    ("orange", r"orange|terracotta|tangerine|apricot|paprika|amber"),
    ("purple", r"purple|violet|lavender|plum|lilac|aubergine|mauve|eggplant"),
]
COLOUR_RE = [(g, re.compile(rf"\b({p})\b", re.I)) for g, p in COLOUR_WORDS]
MATERIAL_WORDS = {
    "velvet": r"velvet|velour",
    "leather": r"leather\w*|leatherette|polyurethane|pu\b|vinyl",
    "rattan": r"rattan|wicker|cane|seagrass|jute|rush|rope",
    "fabric": r"fabric|linen|polyester|cotton|chenille|micro[- ]?fib\w+|microsuede|suede|upholster\w*|chenille|wool|canvas|olefin|boucle|mesh|textile|nylon|tweed|corduroy",
    "stone": r"marble|granite|stone top|concrete|travertine|terrazzo",
    "glass": r"glass",
    "wood": r"wood\w*|oak|pine|walnut|mdf|mdp|particle ?board|plywood|veneer|bamboo|acacia|sheesham|teak|mango|birch|beech|rubberwood|poplar|hardwood|chipboard|timber|mahogany|wenge|maple",
    "metal": r"metal\w*|steel|iron|alumini?um|brass|chrome",
    "plastic": r"plastic|polypropylene|acrylic|resin|abs\b|polycarbonate",
}
SOFT = ["velvet", "leather", "fabric", "rattan", "wood", "plastic", "metal", "stone", "glass"]
HARD = ["stone", "glass", "rattan", "wood", "metal", "plastic", "leather", "velvet", "fabric"]


def english(rec, key):
    vals = [v for v in rec.get(key) or [] if str(v.get("language_tag", "")).startswith("en") and v.get("value")]
    vals.sort(key=lambda v: v["language_tag"] not in ("en_US", "en_GB"))
    return [clean(v["value"]) for v in vals]


def clean(s):
    return re.sub(r"\s+", " ", str(s).replace("�", " ")).strip()


def richness(rec):
    return (bool(english(rec, "item_name")), rec.get("domain_name") == "amazon.com",
            sum(bool(rec.get(k)) for k in ("item_dimensions", "color", "material", "style", "brand", "fabric_type")),
            len(rec.get("bullet_point") or []))


def first(recs, key):
    for r in recs:
        v = english(r, key)
        if v:
            return v[0]
    return None


def colour_of(recs):
    v = first(recs, "color")
    if v:
        return v
    for r in recs:
        for c in r.get("color") or []:
            for s in c.get("standardized_values") or []:
                if any(rx.search(s) for _, rx in COLOUR_RE):
                    return clean(s)
    return None


def colour_group(text, material_group):
    if not text:
        return None
    if re.search(r"\bnatural\b", text, re.I) and not any(rx.search(text) for _, rx in COLOUR_RE):
        return "wood" if material_group in ("wood", "rattan") else "cream"
    hits = sorted((m.start(), g) for g, rx in COLOUR_RE if (m := rx.search(text)))
    if not hits:
        return None
    groups = {g for _, g in hits}
    if "multi" in groups:
        return "multi"
    if re.search(r"[/&+]| and ", text) and len(groups - {"wood", "metal", "brown"}) > 1:
        return "multi"
    return hits[0][1]


def material_group(texts, kind):
    texts = [re.sub(r"stone\s*(&|and)\s*beam", "", t, flags=re.I) if t else t for t in texts]
    order = SOFT if kind in ("chairs", "sofas", "stools", "beds", "other") else HARD
    for text in texts:  # listed material first, then fabric, then the name
        if not text:
            continue
        for g in order:
            if re.search(rf"\b({MATERIAL_WORDS[g]})\b", text, re.I):
                return g
    return None


def brand_key(b):
    return re.sub(r"[^a-z0-9]", "", b.lower().replace("amazon brand", "").replace("&", "and"))


def dims(recs, kind, name):
    headboard = bool(re.search(r"headboard", name, re.I)) and not re.search(r"\bbed\b", name, re.I)
    for r in recs:
        d = r.get("item_dimensions") or {}
        out = {}
        for k in ("height", "length", "width"):
            v = (d.get(k) or {}).get("normalized_value") or {}
            cm = v.get("value", 0) * {"inches": 2.54, "centimeters": 1}.get(v.get("unit"), 0)
            out[k] = round(cm) if 3 <= cm <= (500 if kind != "stools" else 300) else None
        if any(out.values()):
            break
    else:
        return None, None, None
    h, sides = out["height"], [x for x in (out["length"], out["width"]) if x]
    if max([x for x in out.values() if x]) < 20:
        return None, None, None
    w = dp = None
    if headboard and h and len(sides) == 2:
        dp, h, w = sorted([h, *sides])
    elif len(sides) == 2:
        w, dp = max(sides), min(sides)
        if kind == "beds":
            w, dp = dp, w
    if headboard:
        return w, dp, h
    floor = {"sofas": 40, "tables": 15, "beds": 60, "chairs": 25, "desks": 30}.get(kind, 10)
    if w and w < floor:
        w = None
    return w, dp, h if not h or h >= (3 if kind in ("beds", "storage", "other") else 12) else None


SIZE = re.compile(
    r"\b\d+(\.\d+)?\s*(x\s*\d+(\.\d+)?\s*)+(cm|mm|in(ch(es)?)?|\")?"
    r"|\b\d+(\.\d+)?\s*(\"|”|''|cm\b|mm\b|-?inch(es)?\b|in\b|ft\b|feet\b)\s*([WHDL]\b)?", re.I)
NOISE_SEGMENT = re.compile(
    r"^\s*([WHDL]|set of \d+|\d+[- ]?pack|pack of \d+|queen|king|twin|full|single|double|super king|small|medium|large|"
    r"(assembly|kids?|age).*|\(?\d.*)\s*$", re.I)


def colourish(seg, colour):
    s = seg.strip().lower()
    if colour and s == colour.lower():
        return True
    if len(s.split()) > 3:
        return False
    if re.search(r"\b(chair|sofa|table|stool|ottoman|shelf|shelves|cabinet|desk|bed|bench|dresser|frame|headboard|"
                 r"drawers?|legs?|storage|arms?|back|seat|top|base|couch|loveseat|recliner|stand|bookcase|unit)\b", s):
        return False
    return any(rx.search(s) for _, rx in COLOUR_RE) or bool(re.search(r"\b(finish|natural)\b", s))


def tidy(name, brand, colour):
    s = clean(name)
    s = MARKETING.sub(" ", s).strip()
    s = re.sub(r"^(an?|by amazon|umi( by amazon)?)\b[\s\-–—:.]*", "", s, flags=re.I)
    for b in sorted({brand or "", "Amazon Basics", "AmazonBasics", "Stone & Beam", "Stone and Beam", "Rivet",
                     "Movian", "Ravenna Home", "Solimo", "Strathwood", "Pinzon", "AmazonCommercial"}, key=len, reverse=True):
        if b:
            s = re.sub(rf"^\W*{re.escape(b)}\b[\s\-–—:|]*", "", s, flags=re.I)
    s = SIZE.sub(" ", s)
    s = re.sub(r"(,\s*|\s[-–]\s)(height|width|diameter|depth|length|wide|tall|high)\b(?=\s*(,|$))", " ", s, flags=re.I)
    s = re.sub(r"\bby amazon\b", " ", s, flags=re.I)
    s = STYLE_WORDS.sub(" ", s)
    s = re.sub(r"\([^)]*\)?|\[[^\]]*\]?", " ", s)
    parts = [p.strip(" -–—.;:") for p in re.split(r",|\||\s[-–—]\s|;", s)]
    parts = [re.sub(r"\s+", " ", p) for p in parts if p.strip(" -–—.;:")]
    if not parts:
        return None
    keep = [parts[0]] + [p for p in parts[1:] if not NOISE_SEGMENT.match(p) and not colourish(p, colour)]
    out = keep[0]
    for p in keep[1:]:
        if len(out) + len(p) + 2 > 60:
            break
        out += ", " + p
    if len(out) > 60:
        out = out[:61].rsplit(" ", 1)[0]
    out = re.sub(r"(\s+(with|and|for|in|of|the|a|an|to|on|by)|[\s,&/+\-–—.]+)+$", "", out, flags=re.I).strip(" ,-–—")
    return (out[:1].upper() + out[1:]) or None


def kind_of(ptype, name):
    kind = TYPES[ptype]
    n = name.lower()
    has = lambda p: bool(re.search(rf"\b({p})\b", n))
    if kind == "other":
        for g, p in [("desks", "desk"), ("sofas", "sofa|couch|loveseat|futon|sectional"), ("stools", "stool|ottoman|bench|pouf"),
                     ("chairs", "chairs?|recliner|bean ?bag"), ("beds", "bed|headboard"), ("tables", "tables?|nightstand"),
                     ("storage", "shel(f|ves|ving)|cabinet|dresser|bookcase|wardrobe|sideboard|cupboard|rack|chest|organi[sz]er|storage")]:
            if has(p):
                return g
    if kind == "tables" and has("desk"):
        return "desks"
    if kind == "chairs" and has("sofa|couch|loveseat|sectional") and not has("chair"):
        return "sofas"
    if kind == "chairs" and has("bar ?stool|counter stool|ottoman|bench") and not has("chair|recliner"):
        return "stools"
    if kind == "sofas" and has("ottoman|pouf") and not has("sofa|couch|loveseat|sectional|chaise|chair|futon"):
        return "stools"
    return kind


def main():
    recs = []
    for f in sorted(RAW.glob("listings_*.json.gz")):
        with gzip.open(f, "rt", encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                if (r.get("product_type") or [{}])[0].get("value") in TYPES and r.get("main_image_id"):
                    recs.append(r)
    # join listings that share an item id or a main photo
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for r in recs:
        parent[find("i" + r["item_id"])] = find("m" + r["main_image_id"])
    groups = collections.defaultdict(list)
    for r in recs:
        groups[find("i" + r["item_id"])].append(r)

    with gzip.open(RAW / "images.csv.gz", "rt", encoding="utf-8") as fh:
        paths = {row["image_id"]: row["path"] for row in csv.DictReader(fh)}

    spellings = collections.Counter(b for r in recs for b in english(r, "brand"))
    canon = {}
    for b, _ in spellings.most_common():
        canon.setdefault(brand_key(b), re.sub(r"(?i)^amazon brand\W*", "", b))
    canon.update(amazonbasics="AmazonBasics", stoneandbeam="Stone & Beam", ravennahome="Ravenna Home",
                 rivet="Rivet", movian="Movian", solimo="Solimo")

    out, images, dropped = [], {}, collections.Counter()
    for g in groups.values():
        g.sort(key=richness, reverse=True)
        raw_name = first(g, "item_name")
        if not raw_name:
            dropped["no English name"] += 1
            continue
        if NOT_FURNITURE.search(raw_name):
            dropped["not furniture"] += 1
            continue
        lead = g[0]
        image = next((r["main_image_id"] for r in g if r["main_image_id"] in paths), None)
        if not image:
            dropped["no photo"] += 1
            continue
        brand = first(g, "brand")
        if not brand:
            brand = next((b for b in ("Movian", "Rivet", "Stone & Beam", "Ravenna Home", "Solimo", "AmazonBasics", "Alkove") if b.lower() in raw_name.lower()), None)
        brand = canon.get(brand_key(brand), brand) if brand else None
        colour = colour_of(g)
        name = tidy(raw_name, brand, colour)
        if not name or len(name) < 3:
            dropped["no usable name"] += 1
            continue
        kind = kind_of(lead["product_type"][0]["value"], raw_name)
        material = first(g, "material")
        mgroup = material_group([material, first(g, "fabric_type"), name], kind)
        cgroup = colour_group(colour, mgroup)
        w, d, h = dims(g, kind, raw_name)
        style = first(g, "style")
        out.append({"id": lead["item_id"], "name": name, "brand": brand, "type": kind,
                    "material": material[:60] if material else None,
                    "colour": (colour.title() if colour.isupper() or colour.islower() else colour)[:40] if colour else None,
                    "material_group": mgroup, "colour_group": cgroup,
                    "width_cm": w, "depth_cm": d, "height_cm": h, "style_label": style, "variant_group": None})
        images[lead["item_id"]] = paths[image]

    out.sort(key=lambda p: p["id"])
    variants = {}
    for p in out:
        key = p["name"].lower()
        for _, rx in COLOUR_RE:
            key = rx.sub("", key)
        key = (p["brand"], p["type"], re.sub(r"[^a-z]", "", key))
        p["variant_group"] = variants.setdefault(key, p["id"])
    (DATA / "catalogue.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    (CACHE / "images.json").write_text(json.dumps(images), encoding="utf-8")
    print(len(out), "pieces; dropped", dict(dropped))
    print(collections.Counter(p["type"] for p in out).most_common())
    print(collections.Counter(p["brand"] for p in out).most_common(15))
    print({k: round(sum(p[k] is not None for p in out) / len(out), 2) for k in out[0]})


if __name__ == "__main__":
    main()
