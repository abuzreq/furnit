"""How should the exercise choose its pieces, and does picking for longer help?

Rule, written before any result on the test half (also in docs/eval/grids.md):
* Main measure: share of the top 24 that fits either taste after 3 grids, shoppers with two styles, test half.
* A direct version replaces the current mix only with at least +3 points, the 95% interval above 0,
  and no loss of more than 1 point on the less-served taste.
* "Picking more improves recommendations" may be said in the shop only if 5 grids beat 3 grids,
  interval above 0, in both worlds, for the version the shop uses.

Usage: python -m evaluation.grids tune | test      (one process per way and world, about a minute)
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

import numpy as np
from scipy.special import log_ndtr, ndtr

from evaluation.evaluate import OUT, halves, interval, measure, style_of, subset, top_rows
from server import choose, settings as S, taste
from server.catalogue import Catalogue

WAYS = ("mix", "direct 3", "direct 8", "unsure 3", "random")
WORLDS = ("styles", "materials")
GRIDS = 6
PLAUSIBLE, POOL, TOP = 8, 240, 24
W_SKIP = S.W_UNTAPPED_PER_GRID / S.GRID_SIZE
SCALE = np.sqrt(2.0) * S.NOISE


def _push(z, weight):
    """Slope and curvature of one weighted probit answer at z."""
    ratio = np.exp(-0.5 * z * z - 0.5 * np.log(2 * np.pi) - log_ndtr(z))
    return weight * ratio / SCALE, weight * ratio * (z + ratio) / SCALE ** 2


def _updates(mu, var):
    """(shift per unit covariance, shrink) after a tap and after a skip."""
    g1, h1 = _push(mu / SCALE, S.W_TAP)
    g0, h0 = _push(-mu / SCALE, W_SKIP)
    return g1 / (1 + h1 * var), h1 / (1 + h1 * var), -g0 / (1 + h0 * var), h0 / (1 + h0 * var)


def teach_most(cat, gp, pool, count, picker, rng):
    """Add the pieces whose answers should improve the top recommendations most, judged together.

    Keeps several plausible answer histories for the pieces already on the grid. Each candidate is
    scored by how much the best 24 are expected to gain, over a tap and a skip, in every history.
    A tap weighs far more than a skip in the model, so a likely tap would raise the scores even if it
    taught nothing. That average rise is taken out: only telling the two answers apart counts.
    """
    near = pool[np.argsort(-gp.upper[pool], kind="stable")[:POOL * 5 // 8]]
    rest = np.setdiff1d(np.intersect1d(pool, cat.central), near)
    rows = np.unique(np.concatenate([near, rng.permutation(rest)[:POOL - len(near)], np.array(picker.rows, int)]))
    where = {int(r): k for k, r in enumerate(rows)}
    f = cat.feat[rows]
    C = taste.kernel(f, f, gp.length)
    if gp.X is not None:
        C = C - gp.Ks[rows] @ gp.B @ gp.Ks[rows].T
    C = np.repeat(C[None], PLAUSIBLE, 0).astype(np.float32)
    mu = np.repeat(gp.mean[rows][None], PLAUSIBLE, 0).astype(np.float32)
    each = np.arange(PLAUSIBLE)

    def answer(k):
        nonlocal mu, C
        m, col = mu[:, k], C[:, :, k].copy()
        v = np.maximum(col[each, k], 1e-9)
        tap = rng.random(PLAUSIBLE) < ndtr(m / np.sqrt(SCALE ** 2 + v))
        a1, b1, a0, b0 = _updates(m, v)
        mu = mu + col * np.where(tap, a1, a0)[:, None].astype(np.float32)
        C = C - np.where(tap, b1, b0)[:, None, None].astype(np.float32) * col[:, :, None] * col[:, None, :]

    for r in picker.rows:
        answer(where[int(r)])
    best = lambda x: np.partition(x, -TOP, axis=-1)[..., -TOP:].mean(-1)
    while count > 0:
        v = np.maximum(C[:, np.arange(len(rows)), np.arange(len(rows))], 1e-9)
        p = ndtr(mu / np.sqrt(SCALE ** 2 + v))
        a1, _, a0, _ = _updates(mu, v)
        apart = a1 - a0          # C is symmetric: C[m, k] is how piece k moves every other piece
        up, down = ((1 - p) * apart).astype(np.float32), (p * apart).astype(np.float32)
        gain = p * best(mu[:, None, :] + C * up[:, :, None]) + (1 - p) * best(mu[:, None, :] - C * down[:, :, None])
        for k in np.argsort(-gain.mean(0)):
            if rows[k] not in picker.rows and picker.add(rows[k]):
                answer(k)
                break
        else:
            return
        count -= 1


def least_sure(cat, gp, pool, count, picker, rng):
    """Add the pieces whose answers would cut the model's uncertainty over the whole shop most, judged together."""
    sample = np.unique(np.concatenate([rng.permutation(pool)[:500], np.array(picker.rows, int)]))
    f = cat.feat[sample]
    C = taste.kernel(f, f, gp.length)
    if gp.X is not None:
        C = C - gp.Ks[sample] @ gp.B @ gp.Ks[sample].T
    noise = 1 / _push(0.0, S.W_TAP)[1]

    def answer(k):
        nonlocal C
        C = C - np.outer(C[:, k], C[k]) / (C[k, k] + noise)

    for r in picker.rows:
        answer(int(np.searchsorted(sample, r)))
    while count > 0:
        cut = (C * C).sum(0) / (np.diag(C) + noise)
        for k in np.argsort(-cut):
            if sample[k] not in picker.rows and picker.add(sample[k]):
                answer(k)
                break
        else:
            return
        count -= 1


def next_grid(cat, way, p, shown, seed, step):
    rng = choose.rng_for(seed, step)
    if way != "random" and step > 1 and p.has_likes:
        gp = taste.GP(cat, p)
        if way == "mix":
            return choose.grid(cat, p, gp, shown, seed, step)
        pool = np.setdiff1d(np.arange(cat.n), shown)
        picker = choose.Picker(cat, S.GRID_MAX_PER_TYPE, taken=shown)
        if way != "direct 8":
            short = pool[np.argsort(-gp.upper[pool], kind="stable")[:S.SHORTLIST]]
            for draw in gp.sample(short, S.THOMPSON_DRAWS, rng):
                next((j for j in np.argsort(-draw) if picker.add(short[j])), None)
        (least_sure if way == "unsure 3" else teach_most)(cat, gp, pool, S.GRID_SIZE - len(picker.rows), picker, rng)
        picker.fill(rng.permutation(pool), S.GRID_SIZE)
        return picker.rows
    if way != "random" and step > 1:
        return choose.grid(cat, p, taste.GP(cat, p), shown, seed, step)
    picker = choose.Picker(cat, S.GRID_MAX_PER_TYPE, taken=shown)
    picker.fill(rng.permutation(cat.n), S.GRID_SIZE)
    return picker.rows


@lru_cache(4)
def world(name, half):
    cat = Catalogue()
    if name == "styles":
        label = np.array([style_of(p["style_label"]) for p in cat.items])
    else:
        names = sorted(set(cat.material) - {""})
        label = np.array([names.index(m) if m else -1 for m in cat.material])
    rows = halves(cat, label)[half]
    return subset(cat, rows), label[rows]


def work(job):
    from threadpoolctl import threadpool_limits
    name, half, way, seed, first, last = job
    cat, label = world(name, half)
    present = [s for s in np.unique(label) if (label == s).sum() >= 15]
    out = []
    with threadpool_limits(1):
        for j in range(first, last):
            rng = np.random.default_rng([seed, j])          # the same shoppers and slips for every way
            likes = rng.choice(present, 2, replace=False)
            says = np.isin(label, likes) ^ (rng.random(cat.n) < 0.1)
            acts, shown, line = [], [], []
            for step in range(1, GRIDS + 1):
                rows = next_grid(cat, way, taste.Profile(cat, acts), shown, f"{seed}-{j}", step)
                acts.append(("grid", {"shown": [cat.items[i]["id"] for i in rows],
                                      "tapped": [cat.items[i]["id"] for i in rows if says[i]]}))
                shown += [int(i) for i in rows]
                p = taste.Profile(cat, acts)
                m = measure(cat, label, top_rows(cat, taste.GP(cat, p).mean, shown), likes)
                line.append((m["match"], m["less"], float(says[rows].mean())))
            out.append(line)
    return name, way, first, out


def main(half):
    n, seed = (60, 5) if half == "tune" else (200, 77)
    size = 10
    jobs = [(w, half, way, seed, a, a + size) for w in WORLDS for way in WAYS for a in range(0, n, size)]
    got = {}
    with ProcessPoolExecutor(12) as pool:
        for w, way, first, lines in pool.map(work, jobs):
            got.setdefault((w, way), {})[first] = lines
    data = {k: np.array([x for a in sorted(v) for x in v[a]]) for k, v in got.items()}   # shopper, grid, measure
    out = {"shoppers": n, "half": half}
    for w in WORLDS:
        out[w] = {way: {x: [interval(data[w, way][:, g, k]) for g in range(GRIDS)] for k, x in enumerate(("match", "less", "tapped"))} for way in WAYS}
        for other in ("direct 3", "direct 8", "unsure 3", "random"):
            d = data[w, other] - data[w, "mix"]
            out[w][f"{other} minus mix"] = {x: [interval(d[:, g, k]) for g in range(GRIDS)] for k, x in enumerate(("match", "less"))}
        out[w]["gain over 3 grids"] = {way: {x: [interval(data[w, way][:, g, k] - data[w, way][:, 2, k]) for g in range(3, GRIDS)]
                                             for k, x in enumerate(("match", "less"))} for way in WAYS}
    f = lambda t: "%+.1f [%+.1f, %+.1f]" % tuple(100 * v for v in t)
    for w in WORLDS:
        for way in WAYS:
            print(w, way, "match", [round(100 * v[0]) for v in out[w][way]["match"]], "less", [round(100 * v[0]) for v in out[w][way]["less"]],
                  "tapped", [round(100 * v[0]) for v in out[w][way]["tapped"]])
        for other in ("direct 3", "direct 8", "unsure 3", "random"):
            d = out[w][f"{other} minus mix"]
            print("  ", other, "- mix after 3:", f(d["match"][2]), "less", f(d["less"][2]), "| after 6:", f(d["match"][5]))
        print("   mix, 5 grids over 3:", f(out[w]["gain over 3 grids"]["mix"]["match"][1]), " 6 over 3:", f(out[w]["gain over 3 grids"]["mix"]["match"][2]))
    if half == "test":
        (OUT / "grids.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
