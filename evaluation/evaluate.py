"""Simulated shoppers: does the GP serve mixed tastes better than one averaged vector?

The rule was written before any result (docs/designs/design_draft.md, "Evaluation").
Tastes come from seller style labels, used here only and never by the shop.
Usage: python -m evaluation.evaluate tune | test
"""
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from server import choose, settings as S, taste
from server.catalogue import Catalogue

OUT = Path(__file__).resolve().parent.parent / "docs" / "eval"
STEPS, TOP = (8, 16, 32, 64), 24
STYLES = [("mid-century", r"mid-?century"), ("industrial", r"industrial"), ("rustic", r"rustic|farm"),
          ("traditional", r"traditional|classic"), ("glam", r"glam"), ("transitional", r"transitional"),
          ("modern", r"modern|contemporary")]


def style_of(text):
    return next((k for k, (_, rx) in enumerate(STYLES) if re.search(rx, text or "", re.I)), -1)


def subset(cat, rows):
    """A smaller catalogue with the fields the engine reads."""
    c = SimpleNamespace(n=len(rows), median_distance=cat.median_distance)
    c.items = [cat.items[i] for i in rows]
    c.index = {p["id"]: k for k, p in enumerate(c.items)}
    c.variant = [cat.variant[i] for i in rows]
    for f in ("feat", "emb", "look", "type", "brand", "kinds"):
        setattr(c, f, getattr(cat, f)[rows])
    c.central = np.flatnonzero(np.isin(rows, cat.central))
    return c


def halves(cat, label):
    """Split labelled pieces in two, keeping copies of one design together."""
    rows = np.flatnonzero(label >= 0)
    designs = sorted({cat.variant[i] for i in rows})
    first = set(np.random.default_rng(7).permutation(designs)[:len(designs) // 2])
    a = np.array([cat.variant[i] in first for i in rows])
    return {"tune": rows[a], "test": rows[~a]}


def nearest_scores(cat, p):
    out = np.zeros(cat.n)
    if p.liked:
        out += (cat.feat @ cat.feat[p.liked].T).max(1)
    if p.disliked:
        out -= 0.5 * (cat.feat @ cat.feat[p.disliked].T).max(1)
    return out


class Linear:
    """The same GP with only its linear part."""
    def __enter__(self):
        self.old = S.LINEAR_WEIGHT, S.MATERN_WEIGHT
        S.LINEAR_WEIGHT, S.MATERN_WEIGHT = 1.3, 1e-9

    def __exit__(self, *_):
        S.LINEAR_WEIGHT, S.MATERN_WEIGHT = self.old


def linear_scores(cat, p):
    with Linear():
        return taste.GP(cat, p).mean


MODELS = {"gp": lambda c, p: taste.GP(c, p).mean, "average": taste.rival_scores,
          "nearest": nearest_scores, "linear": linear_scores}


def top_rows(cat, scores, answered, k=TOP):
    picker = choose.Picker(cat, taken=answered)     # no copies of answered pieces, none twice
    picker.fill(np.argsort(-scores, kind="stable"), k)
    return picker.rows


def shopper(label, rng, tastes):
    """Answers recorded once, independent of any model. Two tastes are met three to one."""
    present = [s for s in np.unique(label) if (label == s).sum() >= 15]
    likes = rng.choice(present, tastes, replace=False)
    want = np.isin(label, likes)
    p = np.zeros(len(label))
    for s, share in zip(likes, (0.375, 0.125) if tastes == 2 else (0.5,)):
        p[label == s] = share / (label == s).sum()
    p[~want] = 0.5 / (~want).sum()
    seen = rng.choice(len(label), max(STEPS), replace=False, p=p)
    said = np.where(want[seen] ^ (rng.random(len(seen)) < 0.1), 1, -1)     # one answer in ten is wrong
    return likes, [(int(i), int(v)) for i, v in zip(seen, said)]


def measure(cat, label, rows, likes):
    got = label[rows]
    share = [float((got == s).mean()) for s in likes]
    f = cat.feat[rows]
    d = np.sqrt(np.maximum(2 - 2 * f @ f.T, 0))
    return {"match": sum(share), "less": min(share), "variety": float(d[np.triu_indices(len(rows), 1)].mean())}


def run(cat, label, n, tastes, seed, models=MODELS, steps=STEPS):
    res = {m: {k: {x: [] for x in ("match", "less", "variety")} for k in steps} for m in models}
    surprise = []
    for j in range(n):
        rng = np.random.default_rng([seed, j])
        likes, log = shopper(label, rng, tastes)
        for k in steps:
            p = taste.Profile(cat, [("react", {"id": cat.items[i]["id"], "value": v}) for i, v in log[:k]])
            for m, score in models.items():
                r = measure(cat, label, top_rows(cat, score(cat, p), [i for i, _ in log[:k]]), likes)
                for x in r:
                    res[m][k][x].append(r[x])
            if k == 32 and "average" in models and p.liked:
                gp = taste.GP(cat, p)
                pool = np.setdiff1d(np.arange(cat.n), [i for i, _ in log[:k]])
                s = choose.pick_surprises(cat, gp, pool, p.liked, 4, choose.Picker(cat, taken=p.liked))
                rand = rng.choice(pool, 4, replace=False)
                surprise.append((np.isin(label[s], likes).mean() if s else np.nan, np.isin(label[rand], likes).mean()))
    return res, np.array(surprise)


def interval(diff, seed=0):
    diff = np.asarray(diff)
    b = diff[np.random.default_rng(seed).integers(0, len(diff), (4000, len(diff)))].mean(1)
    return float(diff.mean()), float(np.quantile(b, 0.025)), float(np.quantile(b, 0.975))


def verdict(mean, lo, hi):
    return "win" if mean >= 0.03 and lo > 0 else "loss" if mean <= -0.03 and hi < 0 else "tie"


def exercise(cat, label, n, seed):
    """Three adaptive grids against three random grids of the same size, both read by the GP."""
    out = {"adaptive": [], "random": []}
    for j in range(n):
        for way in out:
            rng = np.random.default_rng([seed, j])
            present = [s for s in np.unique(label) if (label == s).sum() >= 15]
            likes = rng.choice(present, 2, replace=False)
            acts, shown = [], []
            for step in range(1, 4):
                p = taste.Profile(cat, acts)
                if way == "adaptive" and step > 1:
                    rows = choose.grid(cat, p, taste.GP(cat, p), shown, f"{seed}-{j}", step)
                else:
                    first = np.random.default_rng([seed, j, step])
                    picker = choose.Picker(cat, S.GRID_MAX_PER_TYPE, taken=shown)
                    picker.fill(first.permutation(cat.n), S.GRID_SIZE)
                    rows = picker.rows
                hit = np.isin(label[rows], likes) ^ (rng.random(len(rows)) < 0.1)
                acts.append(("grid", {"shown": [cat.items[i]["id"] for i in rows],
                                      "tapped": [cat.items[i]["id"] for i, h in zip(rows, hit) if h]}))
                shown += list(rows)
            p = taste.Profile(cat, acts)
            out[way].append(measure(cat, label, top_rows(cat, taste.GP(cat, p).mean, shown), likes))
    return out


def style_check(cat, label):
    """Do the nearest pieces of another type share a seller's style label more often than chance?"""
    rows = np.flatnonzero(label >= 0)
    f, t, b, y = cat.feat[rows], cat.type[rows], cat.brand[rows], label[rows]
    res = {}
    for name, ok in (("another type", t[:, None] != t), ("another type and brand", (t[:, None] != t) & (b[:, None] != b))):
        sim = np.where(ok, f @ f.T, -9)
        near = np.argsort(-sim, 1)[:, :5]
        hit = (y[near] == y[:, None]).mean(1)
        chance = np.array([(y[ok[i]] == y[i]).mean() for i in range(len(rows))])
        res[name] = dict(zip(("lift", "low", "high"), interval(hit - chance)), found=float(hit.mean()), chance=float(chance.mean()))
    return res


def main(mode):
    cat = Catalogue()
    label = np.array([style_of(p["style_label"]) for p in cat.items])
    rows = halves(cat, label)[mode]
    c, y = subset(cat, rows), label[rows]
    print(mode, "pieces", c.n, {STYLES[s][0]: int((y == s).sum()) for s in np.unique(y)})
    if mode == "tune":
        base = S.LENGTH_SCALE_FACTOR, S.LINEAR_WEIGHT, S.RIVAL_DISLIKE
        for dislike in (0.0, 0.25, 0.5, 1.0):
            S.RIVAL_DISLIKE = dislike
            r, _ = run(c, y, 120, 2, 1, {"average": MODELS["average"]}, (32,))
            print("average, dislike", dislike, {k: round(float(np.mean(v)), 3) for k, v in r["average"][32].items()})
        S.RIVAL_DISLIKE = base[2]
        for length in (0.3, 0.45, 0.6, 0.8, 1.0):
            for linear in (0.0, 0.3, 1.0):
                S.LENGTH_SCALE_FACTOR, S.LINEAR_WEIGHT = length, linear
                r, _ = run(c, y, 120, 2, 1, {"gp": MODELS["gp"]}, (32,))
                print("gp, length", length, "linear", linear, {k: round(float(np.mean(v)), 3) for k, v in r["gp"][32].items()})
        return
    out = {"pieces": c.n, "settings": {"length": S.LENGTH_SCALE_FACTOR, "linear": S.LINEAR_WEIGHT, "dislike": S.RIVAL_DISLIKE}}
    for name, tastes, n in (("two tastes", 2, 300), ("one taste", 1, 150)):
        r, sur = run(c, y, n, tastes, 11)
        out[name] = {m: {k: {x: interval(v) for x, v in q.items()} for k, q in z.items()} for m, z in r.items()}
        for other in ("average", "nearest", "linear"):
            out[name]["gp minus " + other] = {k: {x: interval(np.subtract(r["gp"][k][x], r[other][k][x])) for x in ("match", "less")} for k in STEPS}
        out[name]["surprise"] = {"liked": interval(sur[~np.isnan(sur[:, 0]), 0]), "random piece liked": interval(sur[:, 1])}
    out["verdict"] = {k: verdict(*out["two tastes"]["gp minus average"][k]["less"]) for k in STEPS}
    ex = exercise(c, y, 200, 21)
    out["exercise"] = {w: {x: interval([q[x] for q in v]) for x in ("match", "less")} for w, v in ex.items()}
    out["exercise"]["difference"] = {x: interval([a[x] - b[x] for a, b in zip(ex["adaptive"], ex["random"])]) for x in ("match", "less")}
    out["style check"] = style_check(c, y)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    f = lambda t: "%.3f [%.3f, %.3f]" % tuple(t)
    for name in ("two tastes", "one taste"):
        for m in MODELS:
            print(name, m, {k: (round(out[name][m][k]["match"][0], 3), round(out[name][m][k]["less"][0], 3), round(out[name][m][k]["variety"][0], 2)) for k in STEPS})
        for o in ("average", "nearest", "linear"):
            print("  gp -", o, {k: f(out[name]["gp minus " + o][k]["less"]) for k in STEPS})
        print("  surprise", {k: f(v) for k, v in out[name]["surprise"].items()})
    print("verdict", out["verdict"]); print("exercise", {k: {x: f(t) for x, t in v.items()} for k, v in out["exercise"].items()})
    print("style", out["style check"])


if __name__ == "__main__":
    from threadpoolctl import threadpool_limits
    with threadpool_limits(1):
        main(sys.argv[1])
