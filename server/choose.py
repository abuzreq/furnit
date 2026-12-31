"""Choosing what to show: Shop pages, exercise grids, similar pieces and Explore."""
import hashlib
from collections import Counter

import numpy as np

from . import settings as S


def rng_for(*parts):
    digest = hashlib.sha256("|".join(map(str, parts)).encode()).digest()
    return np.random.default_rng(int.from_bytes(digest[:8], "big"))


class Picker:
    """Collects rows while keeping near-copies apart and capping types and looks."""

    def __init__(self, cat, type_cap=None, look_cap=None, taken=()):
        self.cat, self.type_cap, self.look_cap = cat, type_cap, look_cap
        self.rows = []
        self.variants = {cat.variant[i] for i in taken}
        self.types, self.looks = Counter(), Counter()

    def add(self, i, strict=True):
        i = int(i)
        cat = self.cat
        if cat.variant[i] in self.variants:
            return False
        if strict and self.type_cap and self.types[cat.type[i]] >= self.type_cap:
            return False
        if strict and self.look_cap and self.looks[cat.look[i]] >= self.look_cap:
            return False
        self.rows.append(i)
        self.variants.add(cat.variant[i])
        self.types[cat.type[i]] += 1
        self.looks[cat.look[i]] += 1
        return True

    def fill(self, order, size):
        """Take from `order` up to `size` rows; relax the caps only if it cannot be filled."""
        for strict in (True, False):
            for i in order:
                if len(self.rows) >= size:
                    return
                self.add(i, strict)


def varied_order(cat, rows, rng):
    """Pieces drawn in turn from different look groups."""
    groups = {}
    for i in rng.permutation(rows):
        groups.setdefault(cat.look[i], []).append(i)
    queues = list(groups.values())
    queues = [queues[j] for j in rng.permutation(len(queues))]
    depth = 0
    while queues:
        for q in queues:
            yield q[depth]
        depth += 1
        queues = [q for q in queues if len(q) > depth]


def farthest(cat, candidates, away_from, count, picker):
    """Add up to `count` candidates, each as far as possible from `away_from` and each other."""
    candidates = np.asarray(candidates)
    if not len(candidates) or count <= 0:
        return []
    f = cat.feat[candidates]
    nearest = (f @ cat.feat[list(away_from)].T).max(1) if len(away_from) else np.full(len(f), -1.0)
    chosen = []
    for strict in (True, False):
        open_ = np.ones(len(candidates), bool)
        while len(chosen) < count and open_.any():
            live = np.flatnonzero(open_)
            j = live[np.argmin(nearest[live])]
            open_[j] = False
            if picker.add(candidates[j], strict):
                chosen.append(int(candidates[j]))
                nearest = np.maximum(nearest, f @ f[j])
    return chosen


def near_copies(cat, rows):
    """Mask of pieces that are almost the same as one of `rows`: same design, or same type and a near-identical photo."""
    out = np.zeros(cat.n, bool)
    if rows:
        variants = {cat.variant[i] for i in rows}
        out |= np.array([v in variants for v in cat.variant])
        close = cat.emb @ cat.emb[rows].T > S.NEAR_LIKED
        out |= (close & (cat.type[:, None] == cat.type[rows])).any(1)
    return out


def pick_surprises(cat, gp, pool, liked, count, picker):
    """Typical pieces of looks far from every like; among those, the most plausible ones.

    Going for the farthest piece instead finds oddities rather than discoveries.
    """
    looks = {cat.look[i] for i in liked}
    fresh = np.intersect1d(pool, cat.central)
    fresh = fresh[[cat.look[i] not in looks for i in fresh]] if len(fresh) else fresh
    if len(fresh) < 4 * count:
        fresh = pool
    if not len(fresh):
        return []
    nearest = (cat.feat[fresh] @ cat.feat[liked].T).max(1)
    far = fresh[nearest <= np.quantile(nearest, S.SURPRISE_FAR)]
    chosen = []
    upper = gp.upper
    for strict in (True, False):
        for i in far[np.argsort(-upper[far], kind="stable")]:
            if len(chosen) >= count:
                return chosen
            # two surprises on a page never share a look
            if strict and cat.look[i] in {cat.look[j] for j in chosen}:
                continue
            if picker.add(i, strict):
                chosen.append(int(i))
    return chosen


def feed_page(cat, profile, gp, mask, shown, all_types, feed, page):
    """Returns ([(row, slot)], has_more). `shown` are rows already used in this feed."""
    mask = mask.copy()
    mask[list(shown)] = False
    mask[list(profile.reactions)] = False
    everything = np.flatnonzero(mask)
    pool = np.flatnonzero(mask & ~near_copies(cat, profile.liked + profile.disliked))
    if not len(pool):
        pool = everything
    if not len(pool):
        return [], False
    rng = rng_for(feed, page)
    picker = Picker(cat, S.MAX_PER_TYPE if all_types else None, S.MAX_PER_LOOK)
    if not profile.has_likes:
        picker.fill(varied_order(cat, pool, rng), S.PAGE_SIZE)
        out = [(i, "varied") for i in picker.rows]
    else:
        ordered = pool[np.argsort(-gp.mean[pool], kind="stable")]
        picker.fill(ordered, S.PAGE_SIZE - S.SURPRISES)
        best = list(picker.rows)
        liked = profile.liked or [i for rows, v in profile.groups if v == 1 for i in rows]
        surprises = pick_surprises(cat, gp, np.setdiff1d(pool, best), liked, S.SURPRISES, picker)
        picker.fill(ordered, S.PAGE_SIZE)
        out = [(i, "best") for i in picker.rows if i not in surprises]
        for i in surprises:
            out.insert(int(rng.integers(2, len(out) + 1)) if len(out) > 2 else len(out), (i, "surprise"))
    return out, len(everything) > len(out)


def pair_page(cat, profile, piece, mask, shown, all_types):
    """Like feed_page, but around a chosen piece: the closest looks first, no surprises.

    With no type chosen, the piece's own type is left out: the visitor has that one already."""
    mask = mask.copy()
    mask[[piece, *shown, *profile.disliked]] = False
    if all_types:
        mask &= cat.type != cat.type[piece]
    pool = np.flatnonzero(mask)
    picker = Picker(cat, S.MAX_PER_TYPE if all_types else None, taken=[piece])
    picker.fill(pool[np.argsort(-(cat.look_emb[pool] @ cat.look_emb[piece]), kind="stable")], S.PAGE_SIZE)
    return [(i, "pair") for i in picker.rows], len(pool) > len(picker.rows)


def grid(cat, profile, gp, shown, session, step):
    """Grid 2 or 3 of the exercise. `shown` are rows already shown in this session."""
    rng = rng_for(session, step)
    mask = np.ones(cat.n, bool)
    mask[list(shown)] = False
    mask[profile.disliked] = False
    mask[profile.liked] = False
    pool = np.flatnonzero(mask)
    picker = Picker(cat, S.GRID_MAX_PER_TYPE, taken=shown)
    seen = set(shown)
    if profile.has_likes and len(pool):
        short = pool[np.argsort(-gp.upper[pool], kind="stable")[:S.SHORTLIST]]
        for draw in gp.sample(short, S.THOMPSON_DRAWS, rng):
            for j in np.argsort(-draw):
                if picker.add(short[j]):
                    break
    fresh = np.intersect1d(pool, cat.central)
    looks_seen = {cat.look[i] for i in seen.union(picker.rows)}
    unseen = fresh[[cat.look[i] not in looks_seen for i in fresh]] if len(fresh) else fresh
    if len(unseen) < S.GRID_SIZE:
        unseen = fresh if len(fresh) >= S.GRID_SIZE else pool
    farthest(cat, unseen, list(seen) + picker.rows, S.GRID_SIZE - len(picker.rows), picker)
    picker.fill(rng.permutation(pool), S.GRID_SIZE)
    return [picker.rows[j] for j in rng.permutation(len(picker.rows))]


def nearest(cat, centre, pool, count, taken):
    """Closest by appearance, without near-copies of the centre, of `taken` or of each other."""
    picker = Picker(cat, taken=[centre, *taken])
    if len(pool):
        sims = cat.emb[pool] @ cat.emb[centre]
        picker.fill(pool[np.argsort(-sims, kind="stable")], count)
    return picker.rows


def similar(cat, profile, centre, count=4):
    mask = np.ones(cat.n, bool)
    mask[centre] = False
    mask[profile.disliked] = False
    return nearest(cat, centre, np.flatnonzero(mask), count, [])


def explore(cat, profile, gp, centre, per, seen, shown_before, visitor, wanted=None, any_type=False):
    """Up to four directions as (key, label, rows). Empty directions are left out.

    `wanted` is the mask of the visitor's filters. With `any_type` the filters name a type themselves.
    """
    base = np.ones(cat.n, bool) if wanted is None else wanted.copy()
    base[[centre, *seen, *profile.disliked]] = False
    used, out = list(seen), []

    def add(key, label, rows):
        if rows:
            out.append((key, label, rows))
            used.extend(rows)
            base[rows] = False

    def like_centre(mask):
        """Closest first. Across types, compare looks with the type taken out: a table that goes with this chair."""
        pool = np.flatnonzero(mask)
        same = cat.type[pool] == cat.type[centre]
        if len(pool) and not same.any():
            picker = Picker(cat, taken=[centre, *used])
            picker.fill(pool[np.argsort(-(cat.feat[pool] @ cat.feat[centre]), kind="stable")], per)
            return picker.rows
        return nearest(cat, centre, pool, per, used)

    add("similar", "Looks similar", like_centre(base))
    brand = cat.brand[centre]
    if brand:
        add("brand", f"More from {brand}", like_centre(base & (cat.brand == brand)))
    if profile.has_likes:
        pool = np.flatnonzero(base & ~near_copies(cat, profile.liked))
        picker = Picker(cat, taken=[centre, *used])
        picker.fill(pool[np.argsort(-gp.mean[pool], kind="stable")], per)
        add("likes", "Based on your likes", picker.rows)
    mask = base.copy()
    mask[list(shown_before)] = False
    mask[list(profile.reactions)] = False
    if not any_type:
        mask &= cat.type == cat.type[centre]        # something new, but still the kind of piece in the middle
    pool = np.flatnonzero(mask)
    if len(pool):
        sims = cat.feat[pool] @ cat.feat[centre]
        unlike = pool[sims <= np.median(sims)]
        typical = np.intersect1d(unlike, cat.central)
        picker = Picker(cat, taken=[centre, *used])
        picker.fill(varied_order(cat, typical if len(typical) >= 4 * per else unlike, rng_for(visitor, centre)), per)
        add("unseen", "Not seen yet", picker.rows)
    return out
