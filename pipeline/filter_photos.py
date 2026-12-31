"""Keep only pieces whose photo shows one kind of furniture on a plain background.

Run after embed.py and before build_features.py. Room scenes teach the room instead of the
piece, and charts, placeholders and bath accessories are not furniture. The full versions
stay in data/cache, so this step can be changed and run again.
"""
import html
import json
import re
import shutil

import numpy as np
from PIL import Image
from scipy import ndimage

from common import CACHE, DATA, IMG

NAME = re.compile(
    r"suction|shower|bathroom|toilet|\bbasin\b|mirror|hanging (shelf|closet)|closet shelf|storage bin|side storage|soap|"
    r"floating.*shel|shel.*floating|wall[- ](mounted )?(wall )?shel|wall (board|unit)|corner shel|cushion(, .*)?$|"
    r"with footrests gamer|\bmount\b|cantilever|locker", re.I)
SCENE = 0.9      # share of the photo's border that must be near white
MAX_PARTS = 5    # separate shapes in the photo; charts have more
FURNITURE = ["a chair", "a sofa", "a table", "a cabinet", "a bed", "a stool", "a bookcase", "a desk", "an ottoman", "a bench"]
OTHER = ["rolls of plastic wrap", "a metal wall bracket", "text on a blank image", "a cushion cover", "a small box",
         "a kitchen gadget", "a bathroom accessory", "tools and screws", "an electronic device"]


def photo_facts(piece):
    im = Image.open(IMG / f"{piece}_400.webp").convert("RGB")
    a = np.asarray(im, float)
    edge = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)])
    shape = np.asarray(im.convert("L").resize((200, 200))) < 238
    labels, k = ndimage.label(ndimage.binary_dilation(shape, iterations=2))
    sizes = ndimage.sum(shape, labels, range(1, k + 1)) if k else np.zeros(0)
    return (edge.min(1) > 235).mean(), int((np.asarray(sizes) > 80).sum())


def clean_name(name):
    name = re.sub(r"\s*&\w*$", "", html.unescape(name))
    name = re.sub(r"^((from|brand of|by) amazon,?|amazon basics?|basics|essentials)\s+", "", name, flags=re.I).strip(" ,-")
    return name[:1].upper() + name[1:]


def main():
    if not (CACHE / "emb_all.npy").exists():
        shutil.copy(DATA / "emb.npy", CACHE / "emb_all.npy")
        shutil.copy(DATA / "catalogue.json", CACHE / "catalogue_all.json")
    items = json.loads((CACHE / "catalogue_all.json").read_text(encoding="utf-8"))
    emb = np.load(CACHE / "emb_all.npy")
    for p in items:
        p["name"] = clean_name(p["name"])
        if (p["material"] or "").lower().strip() in ("stone", "stone & beam", "beam"):      # the brand, not the material
            p["material"] = None
            p["material_group"] = "stone" if re.search(r"stone|marble", p["name"], re.I) else None
    assert len(items) == len(emb)

    import model as M
    net = M.load()[0]
    margin = (emb @ M.embed_text(net, FURNITURE).T).max(1) - (emb @ M.embed_text(net, OTHER).T).max(1)

    facts = [photo_facts(p["id"]) for p in items]
    name = np.array([bool(NAME.search(p["name"])) for p in items])
    scene = np.array([f[0] < SCENE for f in facts])
    chart = np.array([f[1] > MAX_PARTS for f in facts])
    odd = margin < 0
    keep = ~(name | scene | chart | odd)
    (CACHE / "filtered.json").write_text(json.dumps(
        [{"id": p["id"], "name": p["name"], "why": [w for w, m in (("name", name[i]), ("scene", scene[i]), ("chart", chart[i]), ("odd", odd[i])) if m]}
         for i, p in enumerate(items) if not keep[i]], indent=0), encoding="utf-8")
    (DATA / "catalogue.json").write_text(json.dumps([p for i, p in enumerate(items) if keep[i]], ensure_ascii=False, indent=0), encoding="utf-8")
    np.save(DATA / "emb.npy", emb[keep])
    print("kept", keep.sum(), "of", len(items), "| names", name.sum(), "scenes", scene.sum(), "charts", chart.sum(),
          "not furniture by look", odd.sum(), "of which only by look", (odd & ~name & ~scene & ~chart).sum())


if __name__ == "__main__":
    main()
