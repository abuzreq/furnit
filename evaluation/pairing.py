"""Which measure finds pieces of ANOTHER furniture type that go with a chosen piece?

Truth: pieces a maker sells as one range (same brand, same rare name word, such as "Andrews"), and shared colour and
material. Neither is used by the measures. Usage: python -m evaluation.pairing
"""
import json
from collections import defaultdict

import numpy as np

from evaluation.evaluate import OUT, interval
from server.catalogue import Catalogue
from server.find import Engine, find

TOP = 12


def unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-12)


def main():
    cat = Catalogue()
    engine = Engine(cat)
    centred = np.asarray(cat.emb, float).copy()
    for t in np.unique(cat.type):
        centred[cat.type == t] -= centred[cat.type == t].mean(0)
    ways = {"photos as they are": unit(np.asarray(cat.emb, float)), "type average removed": unit(centred), "taste features": unit(np.asarray(cat.feat, float))}
    built = lambda i, b, k=TOP: np.array(find(engine, b, None, order="match", piece=i)["rows"][:k], int)
    ranges = defaultdict(list)
    for i in range(cat.n):
        for w in engine.name_tokens[i] & engine.range_words:
            if cat.brand[i]:
                ranges[cat.brand[i], w].append(i)
    ranges = {k: np.array(v) for k, v in ranges.items() if len(set(cat.type[v])) > 1}
    # one query piece per range and type, one target type at a time, only where the target type offers a real choice
    rng, cases = np.random.default_rng(0), []
    for rows in ranges.values():
        for a in np.unique(cat.type[rows]):
            for b in np.unique(cat.type[rows]):
                if a != b and b != "other":
                    cases.append((rng.choice(rows[cat.type[rows] == a]), b, rows[cat.type[rows] == b]))
    out = {"ranges": len(ranges), "range cases": len(cases)}
    q = rng.choice(np.flatnonzero((cat.colour != "") & (cat.material != "")), 600, replace=False)
    ways["the search as built"] = None
    for name, x in ways.items():
        hit, chance = [], []
        for i, b, mates in cases:
            pool = np.flatnonzero(cat.type == b)
            top = pool[np.argsort(-(x[pool] @ x[i]))[:TOP]] if x is not None else built(i, b)
            hit.append(np.isin(mates, top).any())
            chance.append(1 - np.prod(1 - TOP / (len(pool) - np.arange(len(mates)))) if len(mates) < len(pool) else 1)
        out[name] = {"a piece of the same range in the first 12": interval(np.array(hit, float))}
        out["by chance"] = {"a piece of the same range in the first 12": [float(np.mean(chance))]}
        for label, v in (("colour", cat.colour), ("material", cat.material)):
            got, base = [], []
            for i in q:
                for b in rng.choice([t for t in np.unique(cat.type) if t not in (cat.type[i], "other")], 2, replace=False):
                    pool = np.flatnonzero((cat.type == b) & (v != ""))
                    top = pool[np.argsort(-(x[pool] @ x[i]))[:TOP]] if x is not None else [j for j in built(i, b, 24) if v[j]][:TOP]
                    got.append((v[top] == v[i]).mean()), base.append((v[pool] == v[i]).mean())
            out[name][f"same {label}"] = interval(np.array(got))
            out["by chance"][f"same {label}"] = [float(np.mean(base))]
    for k, v in out.items():
        print(k, {a: [round(100 * z) for z in b] for a, b in v.items()} if isinstance(v, dict) else v)
    (OUT / "pairing.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
