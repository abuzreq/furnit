"""Writes a synthetic catalogue with the real file names and shapes to data/dev/.

    python -m server.devdata
    FURNIT_DATA=data/dev python -m uvicorn server.app:app --port 8000
"""
import json

import numpy as np
from PIL import Image, ImageDraw

from .settings import ROOT

OUT = ROOT / "data" / "dev"
TYPES = ["chairs", "sofas", "tables", "storage", "beds", "desks", "stools", "other"]
COLOURS = ["white", "cream", "grey", "black", "brown", "wood", "blue", "green"]
MATERIALS = ["wood", "leather", "fabric", "velvet", "metal", "glass", "rattan"]
PHRASES = ["pale wood", "dark wood", "dark metal", "brass", "rounded", "straight lines",
           "soft fabric", "leather", "woven", "slim legs", "chunky", "glass"]


def norm(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


def main(n=600, seed=0):
    rng = np.random.default_rng(seed)
    (OUT / "img").mkdir(parents=True, exist_ok=True)
    looks = rng.integers(0, 40, n)
    types = rng.integers(0, len(TYPES), n)
    emb = norm(norm(rng.normal(size=(40, 768)))[looks] + 0.7 * norm(rng.normal(size=(8, 768)))[types]
               + 0.6 * norm(rng.normal(size=(n, 768)))).astype(np.float32)

    means = np.stack([emb[types == t].mean(0) for t in range(len(TYPES))])
    centred = emb - means[types]
    _, _, vt = np.linalg.svd(centred, full_matrices=False)
    comps = vt[:48]
    feat = norm(centred @ comps.T).astype(np.float32)
    pairs = rng.integers(0, n, (4000, 2))
    median = float(np.median(np.linalg.norm(feat[pairs[:, 0]] - feat[pairs[:, 1]], axis=1)))

    items = []
    for i in range(n):
        colour, material = int(looks[i]) % len(COLOURS), int(looks[i]) % len(MATERIALS)
        ident = f"DEV{i:05d}"
        items.append({
            "id": ident, "name": f"Sample {TYPES[types[i]]} {i}",
            "brand": None if i % 11 == 0 else f"Brand {int(rng.integers(0, 12))}",
            "type": TYPES[types[i]], "material": MATERIALS[material], "colour": COLOURS[colour],
            "material_group": MATERIALS[material], "colour_group": COLOURS[colour],
            "width_cm": None if i % 13 == 0 else int(rng.integers(30, 220)),
            "depth_cm": int(rng.integers(30, 100)), "height_cm": int(rng.integers(30, 180)),
            "style_label": None, "variant_group": f"v{i - (1 if i % 17 == 1 else 0)}",
        })
        hue = (int(looks[i]) * 9) % 256
        img = Image.new("HSV", (900, 900), (hue, 90, 220))
        draw = ImageDraw.Draw(img)
        draw.rectangle([200, 300 + int(types[i]) * 30, 700, 700], fill=(hue, 180, 150))
        draw.text((40, 40), f"{ident} {TYPES[types[i]]}", fill=(0, 0, 0))
        img = img.convert("RGB")
        img.save(OUT / "img" / f"{ident}_900.webp", quality=60)
        img.resize((400, 400)).save(OUT / "img" / f"{ident}_400.webp", quality=60)

    (OUT / "catalogue.json").write_text(json.dumps(items), encoding="utf-8")
    np.save(OUT / "emb.npy", emb)
    np.save(OUT / "feat.npy", feat)
    np.savez(OUT / "feat_meta.npz", type_means=means, pca_components=comps,
             median_distance=median, look_group=looks)
    np.savez(OUT / "phrases.npz", phrases=np.array(PHRASES),
             emb=norm(rng.normal(size=(len(PHRASES), 768))).astype(np.float32))
    first, seen_types = [], {}
    for i in range(n):
        t = items[i]["type"]
        if seen_types.get(t, 0) < 3 and looks[i] not in [looks[j] for j in first]:
            first.append(i)
            seen_types[t] = seen_types.get(t, 0) + 1
        if len(first) == 8:
            break
    (OUT / "first_grid.json").write_text(json.dumps([items[i]["id"] for i in first]))
    print(f"wrote {n} synthetic pieces to {OUT}")


if __name__ == "__main__":
    main()
