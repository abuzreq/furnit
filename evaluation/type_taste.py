"""One taste for everything, or a taste that also depends on the furniture type?

The rule is in docs/eval/type_taste.md, written before the test half was used.
Usage: python -m evaluation.type_taste tune | test
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

import numpy as np

from evaluation.evaluate import OUT, halves, interval, style_of, subset
from evaluation.features import make
from server import choose, settings as S, taste
from server.catalogue import Catalogue

WORLDS = ("styles, one taste", "materials, one taste", "colours, by type", "colours, one exception")
STEPS, TOP, PER_TYPE = (16, 32, 64), 24, 8
TODAY = ("today", 1.0, 0.45)                      # features, how much is shared between types, length scale
CANDIDATES = [TODAY] + [(f, s, n) for f in ("today", "align") for s in (1.0, 0.8, 0.7, 0.6, 0.5) for n in (0.45, 0.55)
                        if (f, s, n) != TODAY]


@lru_cache(8)
def world(name, half, features):
    cat = Catalogue()
    if features != "today":
        cat.feat = make(cat.emb, cat.type, features)
        x = cat.feat[np.random.default_rng(0).choice(cat.n, 2000, replace=False)]
        d = np.sqrt(np.maximum(2 - 2 * x @ x.T, 0))
        cat.median_distance = float(np.median(d[np.triu_indices(len(x), 1)]))
    if name.startswith("styles"):
        label = np.array([style_of(p["style_label"]) for p in cat.items])
    else:
        values = cat.material if name.startswith("materials") else cat.colour
        names = sorted(set(values) - {""})
        label = np.array([names.index(v) if v else -1 for v in values])
    rows = halves(cat, label)[half]
    return subset(cat, rows), label[rows]


def wants(cat, label, name, rng):
    """Which pieces this shopper likes. Two labels, for all types or for each type separately."""
    common = [s for s in np.unique(label) if (label == s).sum() >= 15]
    base = rng.choice(common, 2, replace=False)
    want = np.isin(label, base)
    big = [t for t in np.unique(cat.type) if (cat.type == t).sum() >= 40]
    odd = [] if "one taste" in name else [rng.choice(big)] if "exception" in name else big
    for t in odd:
        here = cat.type == t
        options = [s for s in common if (label[here] == s).sum() >= 4 and ("exception" not in name or s not in base)]
        if len(options) >= 2:
            want[here] = np.isin(label[here], rng.choice(options, 2, replace=False))
    return want


def work(job):
    from threadpoolctl import threadpool_limits
    name, half, seed, first, last, ways, steps = job
    out = []
    with threadpool_limits(1):
        cat, label = world(name, half, "today")
        for j in range(first, last):
            rng = np.random.default_rng([seed, j])
            want = wants(cat, label, name, rng)
            p = np.where(want, 0.5 / want.sum(), 0.5 / (~want).sum())
            seen = rng.choice(cat.n, max(steps), replace=False, p=p)
            said = np.where(want[seen] ^ (rng.random(len(seen)) < 0.1), 1, -1)       # one answer in ten is wrong
            line = []
            for features, shared, length in ways:
                c, _ = world(name, half, features)
                S.SHARED, S.LENGTH_SCALE_FACTOR = shared, length
                for k in steps:
                    prof = taste.Profile(c, [("react", {"id": c.items[i]["id"], "value": int(v)}) for i, v in zip(seen[:k], said[:k])])
                    order = np.argsort(-taste.GP(c, prof).mean, kind="stable")
                    picker = choose.Picker(c, PER_TYPE, taken=seen[:k])
                    picker.fill(order, TOP)
                    met = set(c.type[seen[:k]])
                    new = [t for t in np.unique(c.type) if t not in met and want[c.type == t].any()]
                    unmet = [want[[i for i in order if c.type[i] == t][:8]].mean() for t in new]
                    line.append((want[picker.rows].mean(), np.mean(unmet) if unmet else np.nan))
            out.append(np.array(line, float).reshape(len(ways), len(steps), 2))
    return name, first, out


def run(half, n, seed, ways, steps):
    size = 10
    jobs = [(w, half, seed, a, a + size, ways, steps) for w in WORLDS for a in range(0, n, size)]
    got = {}
    with ProcessPoolExecutor(10) as pool:
        for w, first, lines in pool.map(work, jobs):
            got.setdefault(w, {})[first] = lines
    return {w: np.array([x for a in sorted(v) for x in v[a]]) for w, v in got.items()}     # shopper, way, step, measure


def main(half):
    if half == "tune":
        data = run("tune", 300, 41, CANDIDATES, (32,))
        gains = {w: (d[:, :, 0, 0] - d[:, :1, 0, 0]).mean(0) * 100 for w, d in data.items()}
        print("today", {w: round(100 * d[:, 0, 0, 0].mean(), 1) for w, d in data.items()})
        for k, way in enumerate(CANDIDATES):
            print(way, "  ".join(f"{gains[w][k]:+5.1f}" for w in WORLDS))
        safe = [k for k in range(len(CANDIDATES)) if min(gains[WORLDS[0]][k], gains[WORLDS[1]][k]) >= -0.5]      # half the loss the rule allows, as a margin
        best = max(safe, key=lambda k: gains[WORLDS[2]][k])
        print("chosen: most gain by type among those losing at most half a point elsewhere:", CANDIDATES[best])
        (OUT / "type_taste_choice.json").write_text(json.dumps(CANDIDATES[best]), encoding="utf-8")
        return
    features, shared, length = json.loads((OUT / "type_taste_choice.json").read_text(encoding="utf-8"))
    ways = {"today": TODAY, "candidate": (features, shared, length),
            "cleaner features only": ("align", 1.0, length), "type part only": ("today", shared if shared < 1 else 0.6, length)}
    data = run("test", 300, 902, list(ways.values()), STEPS)
    out = {"shoppers": 300, "ways": ways}
    f = lambda t: "%.1f [%.1f, %.1f]" % tuple(100 * v for v in t)
    for w, d in data.items():
        out[w] = {}
        for k, name in enumerate(ways):
            diff = d[:, k] - d[:, 0]
            out[w][name] = {str(s): {"fits": interval(d[:, k, i, 0]), "minus today": interval(diff[:, i, 0])} for i, s in enumerate(STEPS)}
            ok = ~np.isnan(diff[:, 0, 1])
            if ok.sum() >= 30:
                out[w][name]["unmet types after 16"] = {"n": int(ok.sum()), "fits": interval(d[ok, k, 0, 1]), "minus today": interval(diff[ok, 0, 1])}
            print(w, "|", name, "| fits", [f(d_["fits"])[:4] for d_ in list(out[w][name].values())[:3]], "| minus today", [f(d_["minus today"]) for d_ in list(out[w][name].values())[:3]],
                  "| unmet", f(out[w][name]["unmet types after 16"]["minus today"]) if ok.sum() >= 30 else "-")
    m = lambda w: out[w]["candidate"]["32"]["minus today"]
    out["passes"] = bool(m(WORLDS[2])[0] >= 0.03 and m(WORLDS[2])[1] > 0 and min(m(WORLDS[0])[0], m(WORLDS[1])[0]) >= -0.01)
    print("passes the rule:", out["passes"])
    (OUT / "type_taste.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
