"""The catalogue files, loaded into memory once, and the public shape of a piece."""
import json

import numpy as np

from . import settings as S

TYPE_LABELS = {"chairs": "Chairs", "sofas": "Sofas", "tables": "Tables", "storage": "Storage",
               "beds": "Beds", "desks": "Desks", "stools": "Stools and benches", "other": "Other"}


class Catalogue:
    def __init__(self, folder=S.DATA):
        self.folder = folder
        self.items = json.loads((folder / "catalogue.json").read_text(encoding="utf-8"))
        self.n = len(self.items)
        self.index = {it["id"]: i for i, it in enumerate(self.items)}
        self.emb = np.load(folder / "emb.npy").astype(np.float32)
        self.feat = np.load(folder / "feat.npy").astype(np.float64)
        with np.load(folder / "feat_meta.npz") as meta:
            self.median_distance = float(meta["median_distance"])
            self.look = np.asarray(meta["look_group"]).astype(int)
        with np.load(folder / "phrases.npz") as ph:
            self.phrases = [str(p) for p in ph["phrases"]]
            sims = self.emb @ ph["emb"].astype(np.float32).T
        self.traits, self.trait_z = [], None
        if (folder / "traits.npz").is_file():
            with np.load(folder / "traits.npz") as t:
                if len(t["z"]) == self.n:
                    self.traits, self.trait_z = [str(k) for k in t["keys"]], t["z"].astype(float)
        # how far each piece is above the catalogue's usual similarity to each phrase
        self.phrase_z = (sims - sims.mean(0)) / (sims.std(0) + 1e-8)
        if not (len(self.emb) == len(self.feat) == len(self.look) == self.n):
            raise RuntimeError("catalogue files have different row counts")
        first = json.loads((folder / "first_grid.json").read_text(encoding="utf-8"))
        self.first_grid = [self.index[i] for i in first if i in self.index][:S.GRID_SIZE]

        self.type = np.array([it["type"] for it in self.items])
        # the photo without what every piece of its type shares: used to match looks across furniture types
        look = self.emb.copy()
        for t in np.unique(self.type):
            look[self.type == t] -= look[self.type == t].mean(0)
        self.look_emb = look / np.maximum(np.linalg.norm(look, axis=1, keepdims=True), 1e-12)
        self.kinds = (self.type[:, None] == np.unique(self.type)[None]).astype(float)     # one column per type
        self.variant = [it.get("variant_group") or it["id"] for it in self.items]
        self.material = np.array([it.get("material_group") or "" for it in self.items])
        self.colour = np.array([it.get("colour_group") or "" for it in self.items])
        self.brand = np.array([it.get("brand") or "" for it in self.items])
        self.width = np.array([np.nan if it.get("width_cm") is None else it["width_cm"]
                               for it in self.items], dtype=float)
        # most central pieces of each look group, used when picking "new looks"
        central = []
        for g in np.unique(self.look):
            rows = np.flatnonzero(self.look == g)
            closeness = self.feat[rows] @ self.feat[rows].mean(0)
            keep = max(1, int(len(rows) * S.CENTRAL_FRACTION))
            central.extend(rows[np.argsort(-closeness)[:keep]])
        self.central = np.array(sorted(central))

    def mask(self, type=None, material=None, colour=None, brand=None, width_max=None):
        m = np.ones(self.n, bool)
        if type:
            m &= self.type == type
        if material:
            m &= self.material == material
        if colour:
            m &= self.colour == colour
        if brand:
            m &= self.brand == brand
        if width_max is not None:
            with np.errstate(invalid="ignore"):
                m &= self.width <= width_max
        return m

    def card(self, i, reactions, saved):
        it = self.items[i]
        return {"id": it["id"], "name": it["name"], "brand": it.get("brand"), "type": it["type"],
                "width_cm": it.get("width_cm"), "img": f"/img/{it['id']}_400.webp",
                "img_large": f"/img/{it['id']}_900.webp", "reaction": reactions.get(i, 0),
                "saved": i in saved}

    def detail(self, i, reactions, saved):
        it = self.items[i]
        return {**self.card(i, reactions, saved), "material": it.get("material"),
                "colour": it.get("colour"), "depth_cm": it.get("depth_cm"),
                "height_cm": it.get("height_cm")}

    def meta(self):
        def present(values):
            names, counts = np.unique(values[values != ""], return_counts=True)
            return [str(names[i]) for i in np.argsort(-counts, kind="stable")], counts

        types = [{"id": t, "label": label, "count": int((self.type == t).sum())}
                 for t, label in TYPE_LABELS.items() if (self.type == t).any()]
        brands, counts = np.unique(self.brand[self.brand != ""], return_counts=True)
        widths = self.width[~np.isnan(self.width)]
        return {"types": types,
                "filters": {
                    "materials": present(self.material)[0],
                    "colours": present(self.colour)[0],
                    "brands": [{"name": str(brands[i]), "count": int(counts[i])}
                               for i in np.argsort(-counts, kind="stable")],
                    "width": {"min": float(widths.min()) if len(widths) else 0,
                              "max": float(widths.max()) if len(widths) else 0}}}
