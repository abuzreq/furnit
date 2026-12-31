"""Are the traits named in the Liked page's summary true of the shopper? Simulated, test half, three grids.

A claim such as "dark" is right when all the pieces of the shopper's own taste are darker than the shop's
average. The comparison is the same claims checked against another shopper's taste.
Usage: python -m evaluation.summary_eval [6]      (after 3 screens, or 6)
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from evaluation.evaluate import OUT, interval
from evaluation.grids import next_grid, world
from server import settings as S, summary as V, taste
from server.catalogue import Catalogue


STEPS = 6 if "6" in sys.argv else 3


def work(job):
    from threadpoolctl import threadpool_limits
    name, tastes, first, last, steps = job
    cat, label = world(name, "test")
    whole = Catalogue()
    cat.traits = whole.traits
    z = whole.trait_z[[whole.index[p["id"]] for p in cat.items]]
    cat.trait_z = z - z.mean(0)
    present = [s for s in np.unique(label) if (label == s).sum() >= 15]
    out = []
    with threadpool_limits(1):
        for j in range(first, last):
            rng = np.random.default_rng([301, j])
            likes, other = rng.choice(present, tastes or 1, replace=False), None
            while other is None or set(other) & set(likes):
                other = rng.choice(present, tastes or 1, replace=False)
            says = rng.random(cat.n) < 0.35 if tastes == 0 else np.isin(label, likes) ^ (rng.random(cat.n) < 0.1)
            acts, shown = [], []
            for step in range(1, steps + 1):
                rows = next_grid(cat, "mix", taste.Profile(cat, acts), shown, f"301-{j}", step)
                acts.append(("grid", {"shown": [cat.items[i]["id"] for i in rows], "tapped": [cat.items[i]["id"] for i in rows if says[i]]}))
                shown += [int(i) for i in rows]
            p = taste.Profile(cat, acts)
            gp = taste.GP(cat, p)
            sure = V.traits(cat, p, gp)[:4] if len(p.liked) >= 3 else []
            lean = V.traits(cat, p, gp, S.SUMMARY_LEAN)[:2] if len(p.liked) >= 3 and not sure else []
            true = lambda claims, who: [bool((cat.trait_z[np.isin(label, who)].mean(0)[cat.traits.index(k)] > 0) == end) for k, end, _ in claims]
            out.append([(len(c), float(np.mean(true(c, likes))) if c else None, float(np.mean(true(c, other))) if c else None) for c in (sure, lean)])
    return name, tastes, out


if __name__ == "__main__":
    # 0 tastes: a shopper who taps at random, for whom any claim is a false one
    jobs = [(w, t, a, a + 25, STEPS) for w in ("styles", "materials") for t in (0, 1, 2) for a in range(0, 100, 25)]
    got = {}
    with ProcessPoolExecutor(8) as pool:
        for w, t, lines in pool.map(work, jobs):
            got.setdefault(f"{w}, {t} taste{'s' * (t > 1)}", []).extend(lines)
    out = {}
    for k, both in got.items():
        out[k] = {}
        for level, word in enumerate(("sure", "lean")):
            v = [x[level] for x in both]
            said = [x for x in v if x[0]]
            r = {"shoppers told": round(len(said) / len(v), 2), "claims each": round(float(np.mean([x[0] for x in v])), 2)}
            if not k.endswith("0 taste") and len(said) > 4:
                r.update({"right": interval([x[1] for x in said]), "right for someone else": interval([x[2] for x in said])})
            out[k][word] = r
            print(k, word, {a: b if isinstance(b, float) else [round(x, 2) for x in b] for a, b in r.items()})
    (OUT / f"summary_{STEPS}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
