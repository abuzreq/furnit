"""A few plain sentences on what the shop has learned about someone's taste.

Fixed sentence shapes filled from numbers; no language model. A trait is mentioned only when the
likes themselves and what the taste model expects across the whole shop agree on it.
"""
from collections import Counter

import numpy as np

from . import settings as S

# trait: ((adjective, how it reads after "with"), the same for the other end)
WORDS = {
    "tone": (("pale", "light tones"), ("dark", "deep, dark tones")),
    "warmth": (("cool-toned", "cool greys and blues"), ("warm-toned", "warm browns and rusts")),
    "colour": (("quietly coloured", "quiet colour"), ("colourful", "strong colour")),
    "line": (("rounded", "soft curves"), ("straight-lined", "straight lines and square corners")),
    "weight": (("slender", "slim frames and thin legs"), ("solid", "some weight to them")),
    "detail": (("plain", "very little decoration"), ("detailed", "decorative touches such as tufting or trim")),
    "finish": (("smooth", "smooth, clean surfaces"), ("weathered", "visible grain and worn textures")),
    "make": (("metal-framed", "metal or glass"), ("natural", "natural materials")),
}
MATERIALS = {"wood": "Wood", "leather": "Leather", "fabric": "Woven fabric", "velvet": "Velvet", "metal": "Metal",
             "glass": "Glass", "rattan": "Woven cane", "stone": "Stone"}
ONE = {"chairs": "chair", "sofas": "sofa", "tables": "table", "storage": "storage piece", "beds": "bed",
       "desks": "desk", "stools": "stool"}


def _join(words, last="and"):
    words = list(words)
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + f" {last} " + words[-1]


def _expected(cat, gp):
    """The pieces the model rates highest, the same share of each type so that no type dominates."""
    rows = []
    for t in np.unique(cat.type):
        idx = np.flatnonzero(cat.type == t)
        rows.extend(idx[np.argsort(-gp.mean[idx])[:max(1, round(len(idx) * S.SUMMARY_SHARE))]])
    return np.array(rows)


def traits(cat, profile, gp, sure=S.SUMMARY_SURE):
    """[(key, end, strength)], strongest first. `end` is 0 or 1."""
    likes = cat.trait_z[profile.liked].mean(0)
    shop = cat.trait_z[_expected(cat, gp)].mean(0)
    likes_need = max(S.SUMMARY_CLEAR, sure / np.sqrt(len(profile.liked)))
    found = [(k, int(shop[j] > 0), float(min(abs(shop[j]), abs(likes[j])))) for j, k in enumerate(cat.traits)
             if shop[j] * likes[j] > 0 and abs(shop[j]) > S.SUMMARY_CLEAR and abs(likes[j]) > likes_need]
    return sorted(found, key=lambda x: -x[2])


def summary(cat, profile, gp):
    """{"title", "sentences"} or None when there is too little to say."""
    liked = profile.liked
    if cat.trait_z is None or len(liked) < S.SUMMARY_MIN:
        return None
    clear = traits(cat, profile, gp)[:4]
    out = []
    if clear:
        describe = _join([WORDS[k][end][0] for k, end, _ in clear[:2]], "and" if len(clear) == 2 else ",").replace(" , ", ", ")
        rest = [WORDS[k][end][1] for k, end, _ in clear[2:]]
        out.append(f"You\u2019re drawn to {describe} pieces" + (f", with {', and '.join(rest)}." if rest else "."))
    else:
        lean = traits(cat, profile, gp, S.SUMMARY_LEAN)[:2]
        out.append(f"Your likes lean towards {_join([WORDS[k][end][0] for k, end, _ in lean])} pieces so far. It\u2019s early to be sure."
                   if lean else "Your likes are varied, and no single look stands out yet.")

    counts = Counter(m for m in cat.material[liked] if m)
    if counts:
        m, k = counts.most_common(1)[0]
        if k >= 3 and k >= 0.4 * len(liked) and m in MATERIALS:
            out.append(f"{MATERIALS[m]} runs through " + (f"all {k} of your likes." if k == len(liked) else f"{k} of your {len(liked)} likes."))

    said = {k for k, _, _ in clear or lean}
    z = cat.trait_z[liked]
    both = [(min((z[:, j] > S.SUMMARY_SPLIT).mean(), (z[:, j] < -S.SUMMARY_SPLIT).mean()), k)
            for j, k in enumerate(cat.traits) if k not in said]
    share, k = max(both, default=(0, None))
    if share >= 0.25 and share * len(liked) >= 2:
        out.append(f"You go for both {WORDS[k][0][0]} and {WORDS[k][1][0]} pieces.")
        said.add(k)

    passed = [i for i, signs in zip(profile.rated, profile.signed) if signs[0][0] < 0]
    if len(passed) >= 8:
        away = cat.trait_z[passed].mean(0)
        gap = [(abs(away[j]), k, int(away[j] > 0)) for j, k in enumerate(cat.traits)
               if k not in said and away[j] * z[:, j].mean() < 0 and abs(away[j]) > S.SUMMARY_CLEAR]
        if gap:
            _, k, end = max(gap)
            out.append(f"You tend to pass over {WORDS[k][end][0]} pieces.")

    met = set(cat.type[liked])
    missing = [ONE[t] for t in ONE if t not in met and (cat.type == t).any()]
    if len(missing) > 3:
        out.append(f"So far this rests on {_join(sorted({'stools': 'stools and benches'}.get(t, t) for t in met))}, so we\u2019re guessing about the rest.")
    elif missing:
        out.append(f"You haven\u2019t liked a {_join(missing, 'or')} yet, so we\u2019re guessing there.")
    return {"title": "What we\u2019ve noticed" if clear else "First impressions", "sentences": out}
