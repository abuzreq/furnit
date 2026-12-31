"""The taste profile, computed from the ordered action list, and the two models of it.

GP: every piece has an unknown appeal f, f ~ N(PRIOR_MEAN, K). Evidence says one side
beats another, with a probit likelihood; either side may be the neutral piece fixed at 0.
Fitted with a Laplace approximation. Saves are never an input here.
"""
import numpy as np
from scipy.special import log_ndtr

from . import settings as S

NEUTRAL = -1


class Profile:
    """What the visitor's (not undone) actions add up to. Pieces are catalogue rows."""

    def __init__(self, cat, actions):
        reaction, source, untapped, touched, groups = {}, {}, {}, {}, []
        for order, (kind, p) in enumerate(actions):
            if kind == "react":
                i = cat.index.get(p["id"])
                if i is None:
                    continue
                untapped.pop(i, None)
                touched[i] = order
                if p["value"] == 0:
                    reaction.pop(i, None)
                    source.pop(i, None)
                else:
                    reaction[i] = p["value"]
                    source[i] = S.W_REACT
            elif kind == "grid":
                shown = [cat.index[x] for x in p["shown"] if x in cat.index]
                tapped = {cat.index[x] for x in p["tapped"] if x in cat.index}
                rest = [i for i in shown if i not in tapped]
                for i in tapped:
                    reaction[i] = 1
                    source[i] = min(S.W_TAP, S.W_TAPS_PER_GRID_MAX / len(tapped))
                    untapped.pop(i, None)
                    touched[i] = order
                for i in rest:
                    if i not in reaction:
                        untapped[i] = untapped.get(i, 0.0) + S.W_UNTAPPED_PER_GRID / len(rest)
                        touched[i] = order
            elif kind == "group":
                rows = [cat.index[x] for x in p["item_ids"] if x in cat.index]
                if rows:
                    key = frozenset(rows)
                    groups = [g for g in groups if g[0] != key] + [(key, p["value"])]
        self.reactions = reaction
        self.groups = groups
        self.liked = [i for i in sorted(reaction, key=touched.get, reverse=True) if reaction[i] == 1]
        self.disliked = [i for i in sorted(reaction, key=touched.get, reverse=True) if reaction[i] == -1]
        self.has_likes = bool(self.liked) or any(v == 1 for _, v in groups)
        rated = [i for i in touched if i in reaction or i in untapped]
        self.rated = sorted(rated, key=touched.get)[-S.MAX_RATED:]
        # signed weight per rated piece: positive beats neutral, negative loses to it
        self.signed = []
        for i in self.rated:
            if i in reaction:
                self.signed.append([(reaction[i], source[i])])
            else:
                self.signed.append([(-1, untapped[i])])


def kernel(a, b, length, kinds_a=None, kinds_b=None):
    """How far liking `a` says something about `b`: by look, and less so across furniture types."""
    dot = a @ b.T
    na, nb = (a * a).sum(1)[:, None], (b * b).sum(1)[None, :]
    d = np.sqrt(np.maximum(na + nb - 2 * dot, 0.0)) * (np.sqrt(5.0) / length)
    k = S.LINEAR_WEIGHT * dot + S.MATERN_WEIGHT * (1 + d + d * d / 3) * np.exp(-d)
    return k if kinds_a is None or S.SHARED == 1 else k * (S.SHARED + (1 - S.SHARED) * (kinds_a @ kinds_b.T))


def laplace(K, evidence):
    """evidence: (winner, loser, weight) with NEUTRAL for the neutral piece.
    Returns alpha = K^-1 (mode - mu0) and B = (K + W^-1)^-1."""
    m = len(K)
    win = np.array([e[0] for e in evidence])
    lose = np.array([e[1] for e in evidence])
    weight = np.array([e[2] for e in evidence], float)
    scale = np.sqrt(2.0) * S.NOISE

    def evaluate(f):
        ext = np.append(f, 0.0)          # index -1 reads the neutral 0
        z = (ext[win] - ext[lose]) / scale
        logp = log_ndtr(z)
        ratio = np.exp(-0.5 * z * z - 0.5 * np.log(2 * np.pi) - logp)
        g = np.zeros(m + 1)
        d1 = weight * ratio / scale
        np.add.at(g, win, d1)
        np.add.at(g, lose, -d1)
        h = weight * ratio * (z + ratio) / scale ** 2
        W = np.zeros((m + 1, m + 1))
        np.add.at(W, (win, win), h)
        np.add.at(W, (lose, lose), h)
        np.add.at(W, (win, lose), -h)
        np.add.at(W, (lose, win), -h)
        return float(weight @ logp), g[:m], W[:m, :m]

    eye = np.eye(m)
    f = np.full(m, S.PRIOR_MEAN)
    alpha = np.zeros(m)
    loglik, g, W = evaluate(f)
    best = loglik
    for _ in range(40):
        b = W @ (f - S.PRIOR_MEAN) + g
        a_new = b - np.linalg.solve(eye + W @ K, W @ (K @ b))
        step = 1.0
        while True:
            a_try = alpha + step * (a_new - alpha)
            f_try = S.PRIOR_MEAN + K @ a_try
            ll, g_try, W_try = evaluate(f_try)
            score = ll - 0.5 * a_try @ (f_try - S.PRIOR_MEAN)
            if score >= best - 1e-10 or step < 1e-3:
                break
            step *= 0.5
        moved = np.abs(f_try - f).max()
        alpha, f, g, W, best = a_try, f_try, g_try, W_try, score
        if moved < 1e-5:
            break
    B = np.linalg.solve(eye + W @ K, W)
    return alpha, (B + B.T) / 2


class GP:
    """Posterior over every catalogue piece."""

    def __init__(self, cat, profile):
        points = [cat.feat[i] for i in profile.rated]
        kinds = [cat.kinds[i] for i in profile.rated]
        evidence = []
        for row, signs in enumerate(profile.signed):
            for sign, weight in signs:
                evidence.append((row, NEUTRAL, weight) if sign > 0 else (NEUTRAL, row, weight))
        for rows, value in profile.groups:
            centre = cat.feat[list(rows)].mean(0)
            points.append(centre / (np.linalg.norm(centre) or 1.0))
            kinds.append(cat.kinds[list(rows)].mean(0))       # a mixed group belongs partly to each type
            row = len(points) - 1
            evidence.append((row, NEUTRAL, S.W_GROUP) if value > 0 else (NEUTRAL, row, S.W_GROUP))

        self.cat = cat
        self.length = S.LENGTH_SCALE_FACTOR * cat.median_distance
        prior_var = S.LINEAR_WEIGHT * (cat.feat * cat.feat).sum(1) + S.MATERN_WEIGHT
        if not evidence:
            self.X = None
            self.mean = np.full(cat.n, S.PRIOR_MEAN)
            self.var = prior_var
            return
        self.X, kinds = np.array(points), np.array(kinds)
        alpha, self.B = laplace(kernel(self.X, self.X, self.length, kinds, kinds), evidence)
        self.Ks = kernel(cat.feat, self.X, self.length, cat.kinds, kinds)
        self.mean = S.PRIOR_MEAN + self.Ks @ alpha
        self.var = np.maximum(prior_var - np.einsum("ij,ij->i", self.Ks @ self.B, self.Ks), 1e-9)

    @property
    def upper(self):
        """Plausible appeal: best guess plus uncertainty."""
        return self.mean + np.sqrt(self.var)

    def joint(self, rows):
        """Covariance of the appeal of these pieces, after the answers so far."""
        f, kinds = self.cat.feat[rows], self.cat.kinds[rows]
        cov = kernel(f, f, self.length, kinds, kinds)
        return cov if self.X is None else cov - self.Ks[rows] @ self.B @ self.Ks[rows].T

    def sample(self, rows, draws, rng):
        """Joint posterior samples over a shortlist: (draws, len(rows))."""
        cov = self.joint(rows)
        vals, vecs = np.linalg.eigh((cov + cov.T) / 2)
        root = vecs * np.sqrt(np.maximum(vals, 0.0))
        return self.mean[rows] + rng.standard_normal((draws, len(rows))) @ root.T


def rival_scores(cat, profile):
    """Averaged vector: liked average minus half the disliked average, same answers."""
    total = np.zeros(cat.feat.shape[1])
    for sign, factor in ((1, 1.0), (-1, -S.RIVAL_DISLIKE)):
        vecs, weights = [], []
        for i, signs in zip(profile.rated, profile.signed):
            for s, w in signs:
                if s == sign:
                    vecs.append(cat.feat[i])
                    weights.append(w)
        for rows, value in profile.groups:
            if value == sign:
                centre = cat.feat[list(rows)].mean(0)
                vecs.append(centre / (np.linalg.norm(centre) or 1.0))
                weights.append(S.W_GROUP)
        if vecs:
            avg = np.average(vecs, axis=0, weights=weights)
            total += factor * avg / (np.linalg.norm(avg) or 1.0)
    return cat.feat @ total
