"""Which parts of the search earn their place? Same requests, five versions of the search.

  python -m evaluation.search_eval wishes     hand-written requests with checkable parts
  python -m evaluation.search_eval names      finding a product range by name
  python -m evaluation.search_eval styles     "rustic tables", judged by seller style labels the search never sees
  python -m evaluation.search_eval taste      does putting likes first cost relevance?
  python -m evaluation.search_eval report     writes docs/eval/search.md from the four parts
"""
import json
import random
import sys
import time
import warnings
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")
from evaluation.evaluate import STYLES, style_of  # noqa: E402
from server import find, search, settings as S, taste  # noqa: E402
from server.catalogue import Catalogue  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "docs/eval"
VERSIONS = {
    "Photos only (the old search)": ("looks",),
    "Listing words only": ("words",),
    "Three ways, fused": ("words", "looks", "text"),
    "Fused, then checked": ("words", "looks", "text", "check"),
    "Fused, checked, reranked": ("words", "looks", "text", "check", "rerank"),
}
K = 12
LEATHER = lambda p: p["material_group"] == "leather" or "leather" in p["name"].lower()
W = lambda p, lo, hi: p["width_cm"] is not None and lo <= p["width_cm"] <= hi
H = lambda p, lo, hi: p["height_cm"] is not None and lo <= p["height_cm"] <= hi
IN = lambda p, *w: any(x in p["name"].lower() for x in w)
WISHES = {     # written by hand; the truth is read from the catalogue's own fields and names
    "green sofa under 200 cm": lambda p: p["type"] == "sofas" and p["colour_group"] == "green" and W(p, 0, 200),
    "I need a leather couch that isn't black": lambda p: p["type"] == "sofas" and LEATHER(p) and p["colour_group"] not in ("black", None),
    "couch in grey, max 180cm": lambda p: p["type"] == "sofas" and p["colour_group"] == "grey" and W(p, 0, 180),
    "coffee table between 90 and 120 cm wide": lambda p: IN(p, "coffee table") and W(p, 90, 120),
    "desk that fits a 1.2 m wall": lambda p: p["type"] == "desks" and W(p, 0, 120),
    "tall bookcase over 180 cm high": lambda p: IN(p, "bookcase", "bookshel", "shelf", "shelves", "shelving") and p["type"] == "storage" and H(p, 180, 999),
    "velvet armchair in blue": lambda p: p["type"] == "chairs" and IN(p, "accent", "arm", "living room", "lounge") and IN(p, "velvet") | (p["material_group"] == "velvet") and p["colour_group"] == "blue",
    "white nightstand": lambda p: IN(p, "nightstand", "bedside", "night stand") and p["colour_group"] in ("white",),
    "marble side table": lambda p: IN(p, "side table", "end table", "accent table") and (IN(p, "marble") or p["material_group"] == "stone"),
    "Rivet sofa in blue": lambda p: p["brand"] == "Rivet" and p["type"] == "sofas" and p["colour_group"] == "blue",
    "Stone & Beam leather chair": lambda p: p["brand"] == "Stone & Beam" and p["type"] == "chairs" and LEATHER(p),
    "counter stools under 100cm tall": lambda p: IN(p, "counter", "bar") and p["type"] == "stools" and H(p, 0, 100),
    "narrow console table less than 35 inches wide": lambda p: IN(p, "console", "sofa table", "entryway") and W(p, 0, 89),
    "brown leather recliner": lambda p: IN(p, "reclin") and LEATHER(p) and p["colour_group"] == "brown",
    "loveseat narrower than 150 cm": lambda p: IN(p, "loveseat", "love seat", "2-seat", "2 seat", "two-seat") and W(p, 0, 150),
    "sectional over 3 metres": lambda p: IN(p, "section", "l-shape", "chaise") and p["type"] == "sofas" and W(p, 300, 999),
    "dining table for a small kitchen, up to 120 cm": lambda p: p["type"] == "tables" and IN(p, "dining", "kitchen") and W(p, 0, 120),
    "glass coffee table": lambda p: IN(p, "coffee table") and (IN(p, "glass") or p["material_group"] == "glass"),
    "rattan chair": lambda p: p["type"] == "chairs" and (IN(p, "rattan", "wicker") or p["material_group"] == "rattan"),
    "swivel chair in beige": lambda p: p["type"] == "chairs" and IN(p, "swivel") and p["colour_group"] == "cream",
    "round table no glass": lambda p: p["type"] == "tables" and IN(p, "round") and not IN(p, "glass") and p["material_group"] != "glass",
    "black office chair": lambda p: p["type"] == "chairs" and IN(p, "office", "desk chair", "gaming", "task") and p["colour_group"] == "black",
    "red accent chair": lambda p: p["type"] == "chairs" and p["colour_group"] == "red",
    "storage ottoman": lambda p: IN(p, "ottoman", "pouf") and IN(p, "storage"),
    "pink chair": lambda p: p["type"] == "chairs" and p["colour_group"] == "pink",
    "yellow or mustard sofa": lambda p: p["type"] == "sofas" and p["colour_group"] == "yellow",
    "queen size upholstered bed": lambda p: p["type"] == "beds" and IN(p, "queen"),
    "metal bed frame": lambda p: p["type"] == "beds" and (IN(p, "metal", "steel", "iron") or p["material_group"] == "metal"),
    "dresser at least 120 cm wide": lambda p: IN(p, "dresser", "chest", "drawer") and p["type"] == "storage" and W(p, 120, 999),
    "sofa bed": lambda p: IN(p, "sofa bed", "sleeper", "futon", "daybed", "day bed"),
}
NOUN = {"chairs": "chair", "sofas": "sofa", "tables": "table", "storage": "storage unit", "beds": "bed", "desks": "desk", "stools": "stool"}


def possible(cat, rows):
    """The most that can be shown: one piece per design, as in the shop."""
    return min(K, len({cat.variant[i] for i in rows}))


def bootstrap(values):
    rng = np.random.default_rng(0)
    v = np.array(values, float)
    means = v[rng.integers(0, len(v), (4000, len(v)))].mean(1)
    return [round(float(x), 3) for x in (v.mean(), *np.percentile(means, [2.5, 97.5]))]


def run(e, query, stages, taste_scores=None, order="match"):
    t = time.perf_counter()
    rows = find.find(e, query, None, (), taste_scores, order, stages)["rows"]
    return rows, 1000 * (time.perf_counter() - t)


def compare(e, queries, judge):
    out = {}
    for name, stages in VERSIONS.items():
        got = [run(e, q, stages) for q in queries]
        scores = [judge(q, rows) for q, (rows, _) in zip(queries, got)]
        out[name] = {"score": bootstrap(scores), "p95_ms": round(float(np.percentile([ms for _, ms in got], 95))),
                     "each": {q: round(s, 2) for q, s in zip(queries, scores)}}
        print(f"{name:32} {out[name]['score']}  {out[name]['p95_ms']} ms")
    return out


def main(part):
    if part == "report":
        return report()
    cat = Catalogue()
    e = find.Engine(cat)
    search.warm_up()
    search.embed("ready", None)
    items = cat.items
    if part == "wishes":
        truth = {q: {i for i, p in enumerate(items) if f(p)} for q, f in WISHES.items()}
        print({q: len(t) for q, t in truth.items() if len(t) < 4})
        truth = {q: t for q, t in truth.items() if t}
        out = compare(e, list(truth), lambda q, rows: sum(i in truth[q] for i in rows[:K]) / possible(cat, truth[q]))
    elif part == "names":
        rng = random.Random(4)
        ranges = {}
        for i, names in enumerate(e.name_tokens):
            for t in names & e.range_words:
                ranges.setdefault(t, []).append(i)
        ranges = {t: r for t, r in ranges.items() if 2 <= len(r) <= 40}
        truth = {}
        for t in rng.sample(sorted(ranges), 40):
            p = items[rng.choice(ranges[t])]
            word = next(w for w in p["name"].lower().replace(",", " ").split() if find.tokens(w) == [t])
            truth[f"{word} {NOUN.get(p['type'], '')}"] = {i for i in ranges[t] if items[i]["type"] == p["type"]}
        out = compare(e, list(truth), lambda q, rows: next((1 / (k + 1) for k, i in enumerate(rows[:K]) if i in truth[q]), 0.0))
    elif part == "styles":
        labels = np.array([STYLES[k][0] if (k := style_of(p["style_label"])) >= 0 else "" for p in items])
        cases = {}
        for style in sorted(set(labels) - {""}):
            for typ, noun in NOUN.items():
                known = (cat.type == typ) & (labels != "")
                hit = known & (labels == style)
                if hit.sum() >= 6 and hit.sum() < 0.6 * known.sum():
                    cases[f"{style} {noun}"] = (known, hit)

        def judge(q, rows):
            known, hit = cases[q]
            judged = [i for i in rows[:K] if known[i]]
            return sum(hit[i] for i in judged) / len(judged) if judged else hit.sum() / known.sum()
        names = sorted(cases, key=lambda q: random.Random(q).random())
        choose, held = names[::2], names[1::2]
        full = VERSIONS["Fused, checked, reranked"]
        tried = {}
        for words in (1.0, 1.5, 2.0):
            for weight in (0.5, 1.0):
                S.RRF_WORDS, S.RERANK_WEIGHT = words, weight
                tried[f"words {words}, rerank {weight}"] = round(float(np.mean([judge(q, run(e, q, full)[0]) for q in choose])), 3)
        print("choosing half", tried)
        best = max(tried, key=tried.get)
        S.RRF_WORDS, S.RERANK_WEIGHT = float(best.split()[1].strip(",")), float(best.split()[3])
        print("chosen", best)
        cases = {q: cases[q] for q in held}
        out = compare(e, held, judge)
        out["Chosen"] = {"score": [0, 0, 0], "p95_ms": 0, "each": tried, "best": best}
        out["Chance"] = {"score": bootstrap([h.sum() / k.sum() for k, h in cases.values()]), "p95_ms": 0, "each": {}}
        print("chance", out["Chance"]["score"], list(cases))
    elif part == "taste":
        labels = np.array([STYLES[k][0] if (k := style_of(p["style_label"])) >= 0 else "" for p in items])
        truth = {q: {i for i, p in enumerate(items) if f(p)} for q, f in WISHES.items()}
        full = VERSIONS["Fused, checked, reranked"]
        broad = ["sofa", "chair", "coffee table", "desk", "bookcase", "bed", "bar stool", "nightstand"]
        base = {q: run(e, q, full)[0] for q in [*list(WISHES)[::2], *broad]}      # half of them: this part repeats per taste
        rel = {"match": [], "for_you": []}
        fit = {"match": [], "for_you": []}
        for style in [s for s in sorted(set(labels) - {""}) if (labels == s).sum() >= 90]:
            rng = random.Random(style)
            pool = np.flatnonzero(labels == style)
            other = np.flatnonzero((labels != style) & (labels != ""))
            liked, disliked = rng.sample(list(pool), 10), rng.sample(list(other), 5)
            profile = taste.Profile(cat, [("react", {"id": items[i]["id"], "value": v}) for v, group in ((1, liked), (-1, disliked)) for i in group])
            mean = taste.GP(cat, profile).mean
            for q, rows in base.items():
                mine = run(e, q, full, mean, "for_you")[0]
                for key, r in (("match", rows), ("for_you", mine)):
                    if q in truth and truth[q]:
                        rel[key].append(sum(i in truth[q] for i in r[:K]) / possible(cat, truth[q]))
                    judged = [i for i in r[:K] if labels[i] and i not in liked and i not in disliked]
                    if q in broad and judged:
                        fit[key].append(sum(labels[i] == style for i in judged) / len(judged))
        out = {"relevance": {k: bootstrap(v) for k, v in rel.items()}, "own style in first 12": {k: bootstrap(v) for k, v in fit.items()}}
        print(out)
    (OUT / f"search_{part}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")


def report():
    d = {p: json.loads((OUT / f"search_{p}.json").read_text(encoding="utf-8")) for p in ("wishes", "names", "styles", "taste")}
    pc = lambda s: f"{100 * s[0]:.0f}% ({100 * s[1]:.0f} to {100 * s[2]:.0f})"
    lines = ["| Version | Requests with checkable parts | Range by name | Style words |", "|---|---|---|---|"]
    for v in VERSIONS:
        lines.append(f"| {v} | {pc(d['wishes'][v]['score'])} | {pc(d['names'][v]['score'])} | {pc(d['styles'][v]['score'])} |")
    lines.append(f"| Chance | | | {pc(d['styles']['Chance']['score'])} |")
    print("\n".join(lines))
    print(d["taste"])


if __name__ == "__main__":
    main(sys.argv[1])
