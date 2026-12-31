"""Ways of taking the furniture type out of the photo features, and how much each leaves behind.

Usage: python -m evaluation.features      (labels from the tuning half only)
"""
import numpy as np

DIM = 48


def unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-12)


def root(cov, power):
    vals, vecs = np.linalg.eigh(cov)
    return (vecs * np.maximum(vals, 1e-10) ** power) @ vecs.T


def spreads(x, kind, shrink):
    """How each type varies, pulled towards the average so that small types are not fitted too closely."""
    names = np.unique(kind)
    covs = {t: np.cov(x[kind == t].T) for t in names}
    mean = np.mean([c / np.trace(c) for c in covs.values()], 0) * np.trace(np.cov(x.T))
    return {t: (1 - shrink) * c + shrink * mean * np.trace(c) / np.trace(mean) for t, c in covs.items()}, mean


def make(emb, kind, way, shrink=0.3):
    """`way`: today, align (same spread for every type), shared (directions every type varies in), both."""
    x = np.asarray(emb, float).copy()
    for t in np.unique(kind):
        x[kind == t] -= x[kind == t].mean(0)
    _, _, vt = np.linalg.svd(x - x.mean(0), full_matrices=False)
    if way == "today":
        return unit(x @ vt[:DIM].T)
    y = x @ vt[:160 if way in ("shared", "both") else DIM].T
    if way in ("shared", "both"):
        covs, _ = spreads(y, kind, shrink)
        # a direction counts only as much as the types that vary in it least
        low = np.linalg.inv(np.mean([np.linalg.inv(c / np.trace(c)) for c in covs.values()], 0))
        _, vecs = np.linalg.eigh(low)
        y = y @ vecs[:, ::-1][:, :DIM]
    if way in ("align", "both"):
        covs, mean = spreads(y, kind, shrink)
        for t, c in covs.items():
            y[kind == t] = y[kind == t] @ root(c, -0.5) @ root(mean, 0.5)
    return unit(y)


def report(f, cat, rows, labels, seed=0):
    """Same type among the 10 nearest, and shared labels among the 5 nearest of ANOTHER type over chance."""
    q = np.random.default_rng(seed).choice(cat.n, 800, replace=False)
    variant = np.unique(cat.variant, return_inverse=True)[1]
    s = np.where(variant[q][:, None] == variant[None], -9, f[q] @ f.T)
    out = {"same type": round(float((cat.type[np.argsort(-s, 1)[:, :10]] == cat.type[q][:, None]).mean()), 2)}
    for name, y in labels.items():
        for scope in ("other type", "own type"):
            r = rows[y[rows] >= 0]
            t, v = cat.type[r], variant[r]
            ok = (t[:, None] != t if scope == "other type" else t[:, None] == t) & (v[:, None] != v)
            near = np.argsort(-np.where(ok, f[r] @ f[r].T, -9), 1)[:, :5]
            same = y[r][:, None] == y[r]
            out[f"{name}, {scope}"] = round(float(np.take_along_axis(same, near, 1).mean() - (same & ok).sum() / ok.sum()), 3)
    return out


if __name__ == "__main__":
    from evaluation.evaluate import halves, style_of
    from server.catalogue import Catalogue
    cat = Catalogue()
    code = lambda v: np.array([sorted(set(v)).index(x) if x else -1 for x in v])
    labels = {"style": np.array([style_of(p["style_label"]) for p in cat.items]), "colour": code(cat.colour), "material": code(cat.material)}
    rows = np.unique(np.concatenate([halves(cat, y)["tune"] for y in labels.values()]))
    for way, shrink in (("today", 0), ("align", 0.1), ("align", 0.3), ("shared", 0.3), ("both", 0.1), ("both", 0.3)):
        print(way, shrink, report(make(cat.emb, cat.type, way, shrink), cat, rows, labels))
