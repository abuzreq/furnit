"""Search: retrieve three ways, fuse by rank, check against the listing, rerank, then order by taste.

See "Search" in docs/designs/contract.md for the reasoning behind each step.
"""
import json
import re
from collections import Counter
from functools import lru_cache

import numpy as np
import scipy.sparse as sp
from snowballstemmer import stemmer

from . import choose, search, settings as S, understand

_stemmer = stemmer("english")
_stem = lru_cache(maxsize=60000)(_stemmer.stemWord)
STOP = set("a an and are as at be by for from has have in is it its of on or that the this to was with your you i my me we our can will not no any some".split())
# a listing outside these limits (cm) has its sides mixed up or gives the size of a part: treat it as not listed
PLAUSIBLE = {"chairs": ((35, 200), (40, 150)), "sofas": ((90, 450), (50, 130)), "tables": ((25, 320), (28, 115)), "storage": ((20, 320), (28, 250)),
             "beds": ((70, 240), (20, 220)), "desks": ((50, 260), (60, 160)), "stools": ((25, 220), (25, 135))}
FIELDS = (("name", 3.0), ("head", 1.5), ("nodes", 1.5), ("extra", 1.0), ("bullets", 1.0), ("keywords", 0.25))


def tokens(text):
    return [_stem(w) for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP and len(w) > 1]


class Engine:
    """Everything search needs, prepared once at start."""

    def __init__(self, cat):
        self.cat = cat
        path = cat.folder / "text.json"
        docs = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []
        by_id = {d["id"]: d for d in docs}
        self.docs = []
        for p in cat.items:
            d = by_id.get(p["id"], {})
            self.docs.append({"name": p["name"], "head": d.get("head") or " ".join(str(p.get(k) or "") for k in ("name", "brand", "material", "colour")),
                              **{k: d.get(k, "") for k in ("nodes", "extra", "bullets", "keywords")}})
        self.brands = sorted({p["brand"] for p in cat.items if p.get("brand")})
        self.text_emb = np.load(cat.folder / "text_emb.npy") if (cat.folder / "text_emb.npy").is_file() else None
        if self.text_emb is not None and len(self.text_emb) != cat.n:
            self.text_emb = None
        low = lambda *ks: [" ".join(d[k] for k in ks).lower() for d in self.docs]
        self.title = low("name", "nodes")              # what a piece is
        self.name = [d["name"].lower() for d in self.docs]
        self.facts = low("head", "extra", "bullets")   # what its listing says about it
        self.look_text = [f"{p['name']} {p.get('colour') or ''} {d['extra']}".lower() for p, d in zip(cat.items, self.docs)]
        self.size = {"width": cat.width.copy(),
                     **{k: np.array([np.nan if p.get(f"{k}_cm") is None else p[f"{k}_cm"] for p in cat.items], float) for k in ("depth", "height")},
                     "seat_height": np.array([self._seat(t) for t in self.facts])}
        for i, t in enumerate(cat.type):
            for key, (low, high) in zip(("width", "height"), PLAUSIBLE.get(t, ())):
                if not low <= self.size[key][i] <= high:
                    self.size[key][i] = np.nan
        self.known = set(w for t in self.name for w in re.findall(r"[a-z]+", t))
        self._bm25()
        self._rx = {}

    @staticmethod
    def _seat(text):
        m = re.search(r"seat height\W{0,3}(?:is |of |approx\w*\.? )?(\d+(?:\.\d+)?)\s*(\"|”|''|in|cm)?", text) or \
            re.search(r"(\d+(?:\.\d+)?)\s*(\"|”|''|-?in\w*|cm)[ -]*(?:\w+ )?seat height", text)
        if not m:
            return np.nan
        v = float(m[1]) * (1 if m[2] == "cm" else 2.54)
        return v if 20 < v < 100 else np.nan

    def _bm25(self, k1=1.2, b=0.6):
        """BM25F: field weights go into the term counts, so one strong field cannot be counted twice."""
        vocab, rows, cols, vals = {}, [], [], []
        length = np.zeros(self.cat.n)
        for i, d in enumerate(self.docs):
            tf = Counter()
            for f, w in FIELDS:
                for t, c in Counter(tokens(d[f])).items():
                    tf[t] += w * c
                    length[i] += w * c
            for t, c in tf.items():
                rows.append(i), cols.append(vocab.setdefault(t, len(vocab))), vals.append(c)
        tf = sp.csc_matrix((vals, (rows, cols)), (self.cat.n, len(vocab)))
        df = np.diff(tf.indptr)
        idf = np.log(1 + (self.cat.n - df + 0.5) / (df + 0.5))
        norm = k1 * (1 - b + b * length / length.mean())
        coo = tf.tocoo()
        coo.data = idf[coo.col] * coo.data * (k1 + 1) / (coo.data + norm[coo.row])
        self.vocab, self.bm = vocab, coo.tocsc()
        # words that name a particular piece or range, such as "andrews": rare in names and always there
        names = Counter(t for n in self.name for t in set(tokens(n)))
        self.name_tokens = [set(tokens(n)) for n in self.name]
        # ... opening the name, and never written in small letters in any description, as ordinary words are
        first = Counter(tokens(n)[0] for n in self.name if tokens(n))
        plain = {_stem(w) for d in self.docs for w in re.findall(r"(?<![A-Za-z])[a-z]{3,}", d["bullets"])}
        self.range_words = {t for t, c in names.items() if c <= 60 and first[t] >= 0.6 * c and t not in plain and t not in COMMON and t.isalpha()}

    def bm25(self, text):
        cols = [self.vocab[t] for t in dict.fromkeys(tokens(text)) if t in self.vocab]
        return np.asarray(self.bm[:, cols].sum(1)).ravel() if cols else np.zeros(self.cat.n)

    def has(self, rx, where):
        key = (rx, where)
        if key not in self._rx:
            if len(self._rx) > 400:
                self._rx.clear()
            pattern = re.compile(rf"(?<![a-z])(?:{rx})")
            self._rx[key] = np.array([bool(pattern.search(t)) for t in getattr(self, where)])
        return self._rx[key]

    def check(self, w):
        """How each piece stands against one wish: 1 the listing agrees, 0 it does not say, -1 it disagrees."""
        cat, d, n = self.cat, w.data, self.cat.n
        if w.group == "type":
            return np.where(np.isin(cat.type, d["types"]), 1, -1)
        if w.group == "brand":
            return np.where(cat.brand == d["brand"], 1, -1)
        if w.group == "size":
            v = self.size[d["attr"]]
            with np.errstate(invalid="ignore"):
                ok = (v >= (d["low"] or 0) - 0.5) & (v <= (d["high"] or 1e9) + 0.5)
            return np.where(np.isnan(v), 0, np.where(ok, 1, -1))
        if w.group == "kind":
            hit = self.has(d["rx"], "name") | self.has(d["rx"], "title")
            if d["types"]:
                hit &= np.isin(cat.type, d["types"])
            hit |= np.isin(cat.type, d.get("any_types", ()))
            return np.where(hit, 1, -1)
        if w.group == "colour":
            exact = self.has(re.escape(d["word"]) + r"(?![a-z])", "look_text")
            group = np.isin(cat.colour, d["groups"])
            broad = d["word"] in ("blue", "green", "grey", "gray", "red", "white", "black", "brown", "pink", "yellow", "orange", "purple", "beige", "cream")
            agrees = group | (exact & (cat.colour == "")) if broad else exact
            return np.where(agrees, 1, np.where((cat.colour == "") | (group & ~exact), 0, -1))
        if w.group == "material":
            said = self.has(d["rx"], "look_text") | np.isin(cat.material, d["groups"]) | self.has(rf"(?:solid |real |genuine |top-grain )?(?:{d['rx']})(?= (?:frame|top|legs|base|veneer|upholster))", "facts")
            if d.get("real"):
                said &= ~self.has(r"faux|bonded|vegan|pu leather|leathersoft|imitation|leatherette", "facts")
            return np.where(said, 1, np.where(cat.material == "", 0, -1))
        if w.group == "feature":
            return np.where(self.has(d["rx"], "facts"), 1, 0)
        if w.group == "without":
            if d["kind"] == "brand":
                bad = cat.brand == d["brand"]
            elif d["kind"] == "colour":
                bad = np.isin(cat.colour, d["groups"]) | self.has(re.escape(d["word"]) + r"(?![a-z])", "look_text")
            elif d["kind"] == "material":
                bad = np.isin(cat.material, d["groups"]) | self.has(d["rx"], "facts")
            else:
                bad = self.has(d["rx"], "facts")
            return np.where(bad, -1, 1)
        return np.zeros(n, int)

    def named(self, r):
        """Pieces the request names, such as "the Andrews sofa": all of them carry its rare name words."""
        rare = [t for t in dict.fromkeys(tokens(" ".join(r.rest))) if t in self.range_words]
        if not rare:
            return np.zeros(self.cat.n, bool)
        return np.array([all(t in names for t in rare) for names in self.name_tokens])


# ordinary words that happen to be rare in names: describing words, not names of pieces
COMMON = set(tokens("calm warm cosy cozy small large big tiny low high tall wide narrow slim light dark pale bright neutral reading corner office "
                    "living room bedroom kitchen dining hall wall window simple elegant curved sculptural minimal comfortable comfy soft deep "
                    "modern contemporary classic traditional rustic industrial scandinavian vintage luxury bold organic natural kids child studio "
                    "apartment guest home family work space look looks feel style unusual playful quiet plush chunky solid clean lines legs top base back "
                    "seat frame shape shaped geometric pattern patterned striped floral texture textured statement airy delicate heavy mid century art deco glam "
                    "farmhouse coastal bohemian boho eclectic french country retro sleek cute fun relaxed formal casual oversized compact thin thick"))


def fuse(lists, n):
    """Reciprocal rank fusion of (scores, weight) lists. Zero scores in a list do not count as found."""
    total = np.zeros(n)
    for scores, weight in lists:
        order = np.argsort(-scores, kind="stable")[:S.SEARCH_DEPTH]
        order = order[scores[order] > 0]
        total[order] += weight / (S.RRF_K + np.arange(len(order)))
    return total


def scaled(x):
    lo, hi = float(np.min(x)), float(np.max(x))
    return (x - lo) / (hi - lo) if hi > lo else np.zeros(len(x))


# "tables that go with this couch": with a chosen piece these words only repeat what the piece already says
PAIRING = [re.compile(p, re.I) for p in (
    r"\b(?:that |which |to )?(?:would |could |should )?(?:looks?|goe?s?|match(?:es)?|pairs?|similar)\b[^,]*?\b(?:this|it|that|my|the)\b(?:\s+(?:same\s+)?\w+)?",
    r"\b(?:in |with |of )?(?:the |a )?(?:same|similar|matching) (?:style|look|feel|vibe|design)\b",
    r"\b(?:that |which )?(?:looks? )?(?:similar|alike|matching)\b")]


def without_pairing_words(text):
    for p in PAIRING:
        text = p.sub(" ", text)
    return " ".join(text.split())


def find(engine, text, photo, ignore=(), taste=None, order="for_you", stages=("words", "looks", "text", "check", "rerank"), piece=None):
    """Returns a dict with the rows to show and what to say about them. `taste` is one score per piece, or None.
    `piece` is the row of a chosen piece: results share its look, whatever their type."""
    cat, n = engine.cat, engine.cat.n
    if piece is not None:
        text = without_pairing_words(text)
    r = understand.read(text, engine.brands, engine.known) if text else understand.Request()
    r.wishes = [w for w in r.wishes if w.key not in ignore]
    rest = r.rest
    # with nothing checkable in it, a request is about looks: photos lead, and literal words count for little
    about_looks = bool(text) and not r.wishes and "check" in stages
    if "check" not in stages:
        r.wishes = []
    marks = {w.key: engine.check(w) for w in r.wishes}
    note = None

    # firm wishes narrow the shop before retrieval, so good matches are never lost further down a list
    def allowed(wishes):
        ok = np.ones(n, bool)
        for w in wishes:
            if w.firm:
                ok &= marks[w.key] == 1 if w.group in ("size", "type", "brand") else marks[w.key] >= 0
        return ok

    kinds = [w for w in r.wishes if w.group == "kind"]
    strict = allowed(r.wishes)
    for w in kinds:
        strict &= marks[w.key] == 1
    named = engine.named(r) if text and "check" in stages else np.zeros(n, bool)
    relaxed = []
    if (named & strict).any():
        pool = named & strict
    elif named.any() and (r.ask or not strict.any()):
        pool = named
    else:
        named[:] = False
        pool = strict
        for group in ("size", "without", "kind", "brand", "type"):      # give up the least telling wish first
            if pool.any():
                break
            dropped = [w for w in r.wishes if w.group == group and w not in relaxed]
            if dropped:
                relaxed += dropped
                keep = [w for w in r.wishes if w not in relaxed]
                pool = allowed(keep)
                for w in keep:
                    if w.group == "kind":
                        pool &= marks[w.key] == 1
        if relaxed:
            note = "Nothing we list fits all of that. These come closest, without " + " or ".join(f"\u201c{w.label}\u201d" for w in relaxed) + "."

    if piece is not None:
        pool = pool & (np.arange(n) != piece)

    # retrieve three ways, plus the photo or the chosen piece, inside the pool
    lists, looks = [], None
    if text and (piece is None or rest):       # with a chosen piece, words that are already checked add nothing
        words = r.words or r.looks or text
        if "looks" in stages:
            looks = cat.emb @ search.embed(r.looks or text, None)
            lists.append((np.where(pool, looks + 1, 0), S.RRF_LOOKS))
        if "words" in stages:
            lists.append((np.where(pool, engine.bm25(words), 0), S.RRF_WORDS * (S.LOOKS_TEXT if about_looks else 1)))
        if "text" in stages and engine.text_emb is not None:
            v = search.embed_sentence(r.looks or text)
            if v is not None:
                lists.append((np.where(pool, engine.text_emb @ v + 1, 0), S.RRF_TEXT * (S.LOOKS_TEXT if about_looks else 1)))
    if photo is not None:
        lists.append((np.where(pool, cat.emb @ search.embed("", photo) + 1, 0), S.RRF_PHOTO if text else 1.0))
    if piece is not None:
        lists.append((np.where(pool, cat.look_emb @ cat.look_emb[piece] + 1, 0), S.RRF_PHOTO if lists else 1.0))
    fused = fuse(lists, n)
    rows = np.flatnonzero(pool & (fused > 0))

    # check colour, material and features: pieces that agree with more of them go first
    soft = [w for w in r.wishes if not w.firm and w.group != "kind"]
    fit = np.zeros(n)
    for w in soft:
        fit += marks[w.key]
    full = (fit == len(soft)) if soft else np.ones(n, bool)
    # a piece named as the kind asked for goes before one that only sits in a store category of that name
    tier = 2 * fit
    for w in kinds:
        if w not in relaxed:
            tier += engine.has(w.data["rx"], "name") | np.isin(cat.type, w.data.get("any_types", ()))
    rows = rows[np.lexsort((-fused[rows], -tier[rows]))]
    exact = int((pool & full).sum())
    if soft and not note and not (pool & full).any() and len(rows):
        note = "No listing confirms all of that, so these come closest."

    # rerank the best candidates by reading the request beside each listing
    head = rows[:S.SEARCH_CANDIDATES]
    score = scaled(fused[head]) if len(head) else np.zeros(0)
    if text and "rerank" in stages and rest and not about_looks and len(head) > 1 and not r.superlative:
        k = min(S.RERANK_TOP, len(head))
        read = search.rerank(r.words or text,
                             [f"{engine.docs[i]['head']}. {engine.docs[i]['bullets']}"[:S.RERANK_CHARS] for i in head[:k]])
        if read is not None:
            score[:k] += S.RERANK_WEIGHT * scaled(read)
    fit_head = tier[head] if len(head) else np.zeros(0)

    # order for the designer, only among pieces that satisfy the request equally well
    personal = taste is not None and not r.superlative and not named.any()
    if len(head):
        if personal and order == "for_you":
            relevance = scaled(score)
            close = relevance >= np.sort(relevance)[::-1][min(S.TASTE_WITHIN, len(head)) - 1]
            liking = scaled(np.argsort(np.argsort(taste[head])).astype(float))
            blended = np.where(close, 1 + (1 - S.TASTE_WEIGHT) * relevance + S.TASTE_WEIGHT * liking, relevance)
            head = head[np.lexsort((-blended, -fit_head))]
        else:
            head = head[np.lexsort((-score, -fit_head))]
    if r.superlative:
        attr, sign = r.superlative
        value = engine.size[attr]
        among = rows[full[rows] & ~np.isnan(value[rows])]
        head = among[np.argsort(-sign * value[among], kind="stable")]

    picker = choose.Picker(cat)
    if named.any():
        picker.rows = [int(i) for i in head[:S.SEARCH_RESULTS]]      # asking about one range: show every version
    else:
        picker.fill(head, S.SEARCH_RESULTS)
    if r.not_sold:
        note = "Furnit only has furniture, so these are the closest pieces."
    return {"rows": picker.rows, "answer": answer(engine, r, picker.rows, named & pool, exact, relaxed), "note": note,
            "understood": [{"key": w.key, "label": w.label} for w in r.wishes if w not in relaxed],
            "order": "for_you" if personal and order == "for_you" else "match", "can_personalise": bool(personal)}


def _join(values, last="and", most=6):
    values = list(dict.fromkeys(v for v in values if v))
    if len(values) > most:
        return ", ".join(values[:most]) + f" and {len(values) - most} more"
    return values[0] if len(values) == 1 else ", ".join(values[:-1]) + f" {last} " + values[-1]


def answer(engine, r, rows, named, exact, relaxed):
    """One plain sentence from listing facts, or None. Says "we list", because the listing is all we know."""
    items = engine.cat.items
    if not rows:
        return None
    cm = lambda v: f"{v:.0f} cm"
    noun = {"width": "wide", "depth": "deep", "height": "high"}
    if r.superlative:
        attr, sign = r.superlative
        v = engine.size[attr][rows[0]]
        return f"{items[rows[0]]['name']} comes first: it is {cm(v)} {noun[attr]}." if not np.isnan(v) and not relaxed else None
    if r.ask == "count":
        return None if relaxed else f"We list {exact} {'piece that fits' if exact == 1 else 'pieces that fit'}."
    if named.any():
        idx = np.flatnonzero(named)
        colours = [w for w in r.wishes if w.group in ("colour", "material")]
        names = list(dict.fromkeys(items[i]["name"] for i in idx))
        subject, verb = (names[0], "is") if len(names) == 1 else ("Pieces with that name", "are")
        if r.ask in ("colour", "exists", "material") and colours:
            hits = [i for i in idx if all(engine.check(w)[i] == 1 for w in colours)]
            what = _join([w.label.lower() for w in colours])
            return (f"Yes, we list {len(hits)} in {what}." if hits else f"We do not list it in {what}.")
        if r.ask in ("width", "depth", "height", "seat_height"):
            v = engine.size[r.ask][idx]
            v = v[~np.isnan(v)]
            word = noun.get(r.ask, "from floor to seat")
            if not len(v):
                return f"The {r.ask.replace('_', ' ')} is not listed for that piece."
            return f"{subject} {verb} {cm(v.min())} {word}." if v.max() - v.min() < 1 else f"{subject} {verb} {v.min():.0f} to {cm(v.max())} {word}, depending on the version."
        if r.ask == "size":
            i = next((i for i in idx if all(items[i].get(f"{k}_cm") for k in noun)), None)
            if i is None:
                return "The full size is not listed for that piece."
            return f"{items[i]['name']} is " + ", ".join(f"{cm(items[i][k + '_cm'])} {w}" for k, w in noun.items()) + "."
        if r.ask in ("material", "colour", "brand"):
            values = [items[i].get(r.ask) for i in idx]
            if not any(values):
                return f"The {r.ask} is not listed for that piece."
            said = _join([str(v) for v in values if v])
            return {"material": f"The listing gives the material as {said}.", "colour": f"It is listed in {said}.", "brand": f"It is made by {said}."}[r.ask]
    if r.ask == "exists":
        return f"Yes, we list {exact} {'piece that fits' if exact == 1 else 'pieces that fit'}." if exact and not relaxed and r.wishes else None
    return None
