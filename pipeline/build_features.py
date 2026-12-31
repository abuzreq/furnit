"""emb.npy -> feat.npy, feat_meta.npz, phrases.npz, first_grid.json; also merges near-identical photos into variant groups."""
import json

import numpy as np
from PIL import Image
from sklearn.cluster import KMeans

from common import DATA, SMALL, load_catalogue

TYPES = ["chairs", "sofas", "tables", "storage", "beds", "desks", "stools", "other"]
DIM, LOOKS = 48, 40
NEAR_COPY = 0.975  # cosine between photos of one brand and type

PHRASES = [
    "pale wood", "mid-toned wood", "dark wood", "visible wood grain", "dark metal", "shiny brass-coloured metal",
    "polished chrome", "slim metal frame", "glass surface", "stone-look top", "woven cane", "tufted leather",
    "smooth leather", "soft woven fabric", "plush velvet", "textured fabric", "moulded plastic", "white painted finish",
    "black finish", "cream and beige", "soft grey", "charcoal", "warm brown", "deep blue", "green", "warm red and rust",
    "blush pink", "mustard yellow", "bright colour", "two-tone", "rounded shapes", "straight lines", "sharp angles",
    "curved back", "low and wide", "tall and narrow", "chunky and solid", "light and slender", "thin tapered legs",
    "crossed legs", "raised on legs", "sits flat on the floor", "deep cushions", "button tufting", "nailhead trim",
    "open shelves", "closed doors and drawers", "rolled arms", "high back", "channel stitching", "slatted", "compact",
]


def unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-12)


def merge_variants(items, emb):
    parent = list(range(len(items)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    named, blocks = {}, {}
    for i, p in enumerate(items):
        parent[find(i)] = find(named.setdefault(p["variant_group"], i))
        blocks.setdefault((p["brand"], p["type"]), []).append(i)
    for idx in blocks.values():
        sim = emb[idx] @ emb[idx].T
        for a, b in zip(*np.nonzero(np.triu(sim > NEAR_COPY, 1))):
            parent[find(idx[a])] = find(idx[b])
    for i, p in enumerate(items):
        p["variant_group"] = items[find(i)]["id"]


def clean_photo(piece):
    """White border and a subject of sensible size."""
    a = np.asarray(Image.open(SMALL / f"{piece}.jpg").convert("RGB"), dtype=float)
    border = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)])
    h, w = a.shape[:2]
    return (border.min(1) > 240).mean() > 0.96 and 0.6 < w / h < 1.7 and 0.15 < (a.min(2) < 235).mean() < 0.65


def first_grid(items, feat, look):
    """Eight good photos from eight far-apart look groups, at most two of a type."""
    candidates = []  # best candidates per look group: central, clean, fully described
    for g in range(LOOKS):
        idx = np.nonzero(look == g)[0]
        centre = unit(feat[idx].mean(0))
        for i in idx[np.argsort(-(feat[idx] @ centre))]:
            p = items[i]
            if p["width_cm"] and p["colour_group"] and p["brand"] in ("Rivet", "Stone & Beam", "Ravenna Home", "Movian") \
                    and clean_photo(p["id"]):
                candidates.append(int(i))
                break
    chosen = [max(candidates, key=lambda i: (items[i]["type"] == "chairs", (look == look[i]).sum()))]
    while len(chosen) < 8:
        types = [items[i]["type"] for i in chosen]
        allowed = [i for i in candidates if i not in chosen and types.count(items[i]["type"]) < 2]
        chosen.append(max(allowed, key=lambda i: min(np.linalg.norm(feat[i] - feat[j]) for j in chosen)))
    return [items[i]["id"] for i in chosen]


def main():
    items = load_catalogue()
    emb = np.load(DATA / "emb.npy")
    assert len(items) == len(emb), "rerun embed.py"

    means = np.stack([emb[[p["type"] == t for p in items]].mean(0) if any(p["type"] == t for p in items)
                      else np.zeros(emb.shape[1]) for t in TYPES]).astype("float32")
    resid = emb - means[[TYPES.index(p["type"]) for p in items]]
    _, _, vt = np.linalg.svd(resid - resid.mean(0), full_matrices=False)
    comps = vt[:DIM].astype("float32")
    feat = unit(resid @ comps.T).astype("float32")

    sample = feat[np.random.default_rng(0).choice(len(feat), min(2000, len(feat)), replace=False)]
    dist = np.sqrt(np.maximum(2 - 2 * sample @ sample.T, 0))
    median = float(np.median(dist[np.triu_indices(len(sample), 1)]))
    look = KMeans(LOOKS, n_init=4, random_state=0).fit_predict(feat).astype("int64")

    np.save(DATA / "feat.npy", feat)
    np.savez(DATA / "feat_meta.npz", type_means=means, pca_components=comps, median_distance=median,
             look_group=look, types=np.array(TYPES))

    merge_variants(items, emb)
    (DATA / "catalogue.json").write_text(json.dumps(items, ensure_ascii=False, indent=0), encoding="utf-8")

    import model as M
    text = M.embed_text(M.load()[0], [f"furniture, {p}" for p in PHRASES])
    np.savez(DATA / "phrases.npz", phrases=np.array(PHRASES), emb=text)

    grid = DATA / "first_grid.json"
    if (DATA / "first_grid_picked.json").exists():  # hand-checked choice wins
        ids = json.loads((DATA / "first_grid_picked.json").read_text())
    else:
        ids = first_grid(items, feat, look)
    grid.write_text(json.dumps(ids))

    groups = len({p["variant_group"] for p in items})
    print("feat", feat.shape, "median", round(median, 3), "looks", np.bincount(look).min(), np.bincount(look).max(),
          "variant groups", groups, "phrases", text.shape, "grid", ids)


if __name__ == "__main__":
    main()
