"""Liked pieces grouped by look, named with look words."""
import hashlib

import numpy as np
from sklearn.cluster import AgglomerativeClustering

from . import settings as S


def _name(cat, rows, used):
    z = cat.phrase_z[rows].mean(0)
    picks = [j for j in np.argsort(-z) if cat.phrases[j] not in used]
    words = [cat.phrases[picks[0]]]
    if len(picks) > 1 and z[picks[1]] > 0.5:
        words.append(cat.phrases[picks[1]])
    used.update(words)
    name = ", ".join(words)
    return name[:1].upper() + name[1:]


def _state(rows, corrections):
    ids = set(rows)
    for members, value in reversed(corrections):
        if len(ids & members) / len(ids | members) >= S.GROUP_MATCH:
            return value
    return 0


def liked_groups(cat, profile):
    """Returns ([(group_id, name, rows, state)], other_rows)."""
    liked = profile.liked
    if len(liked) < S.MIN_GROUP:
        return [], list(liked)
    labels = AgglomerativeClustering(
        n_clusters=None, linkage="average",
        distance_threshold=S.GROUP_CUT * cat.median_distance,
    ).fit_predict(cat.feat[liked])
    clusters = {}
    for row, label in zip(liked, labels):
        clusters.setdefault(label, []).append(row)
    big = sorted((c for c in clusters.values() if len(c) >= S.MIN_GROUP), key=len, reverse=True)
    big = big[:S.MAX_GROUPS]
    grouped = {i for c in big for i in c}
    used, out = set(), []
    for rows in big:
        ident = hashlib.sha256("|".join(sorted(cat.items[i]["id"] for i in rows)).encode()).hexdigest()[:12]
        out.append((ident, _name(cat, rows, used), rows, _state(rows, profile.groups)))
    return out, [i for i in liked if i not in grouped]
