"""Listing text for search: data/text.json (one record per piece, catalogue order) and data/text_emb.npy.

Seller style labels are left out on purpose: they are the answer key of the evaluation.
"""
import gzip
import html
import json
import os
import re

import numpy as np

from common import DATA, RAW, load_catalogue

os.environ.setdefault("HF_HUB_OFFLINE", "1")
TEXT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
BOILERPLATE = re.compile(r"free return|warranty|30[- ]day|customer service|amazon brand|an amazon|satisfaction|money back|"
                         r"^\W*$|see (image|detail)|click|return policy|if (you are|for any reason)", re.I)
SKIP_NODES = re.compile(r"categor|department|self service|custom stores|special features|home & kitchen|brands?$|"
                        r"subscribe|promotion|stores|outlet|arborist|^\w{8}-|_\w+_|\d{3,}|deal|prime|launch|asin", re.I)


def english(record, key):
    out = []
    for v in record.get(key) or []:
        if isinstance(v, dict) and v.get("value") and str(v.get("language_tag", "en")).lower().startswith("en"):
            text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(str(v["value"])))).strip()
            if text and text not in out:
                out.append(text)
    return out


def main():
    items = load_catalogue()
    want = {p["id"]: {"bullets": [], "keywords": [], "nodes": [], "extra": []} for p in items}
    for path in sorted(RAW.glob("listings_*.json.gz")):
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            for line in fh:
                d = json.loads(line)
                r = want.get(d["item_id"])
                if r is None:
                    continue
                add = lambda key, values: r[key].extend(v for v in values if v not in r[key])
                add("bullets", [b for b in english(d, "bullet_point") + english(d, "product_description")
                                if not BOILERPLATE.search(b)])
                add("keywords", english(d, "item_keywords"))
                add("extra", [v for k in ("fabric_type", "finish_type", "item_shape", "pattern", "material", "color")
                              for v in english(d, k)])
                for node in d.get("node") or []:
                    for part in str(node.get("node_name", "")).strip("/").split("/"):
                        if part and part.isascii() and not SKIP_NODES.search(part):
                            add("nodes", [part])
    out = []
    for p in items:
        r = want[p["id"]]
        size = ", ".join(f"{p[k]} cm {w}" for k, w in (("width_cm", "wide"), ("depth_cm", "deep"), ("height_cm", "high")) if p[k])
        head = ". ".join(x for x in (p["name"], f"By {p['brand']}" if p["brand"] else "", f"Material: {p['material']}" if p["material"] else "",
                                     f"Colour: {p['colour']}" if p["colour"] else "", size) if x)
        out.append({"id": p["id"], "head": head, "bullets": " ".join(b[:260] for b in r["bullets"][:8])[:1100],
                    "keywords": " ".join(r["keywords"])[:700], "nodes": ", ".join(r["nodes"][:12]), "extra": ", ".join(r["extra"][:10])[:300]})
    (DATA / "text.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")

    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer(TEXT_MODEL, device="cpu")
    emb = model.encode([f"{t['head']}. {t['bullets'][:500]}" for t in out], batch_size=64, normalize_embeddings=True)
    np.save(DATA / "text_emb.npy", emb.astype("float32"))
    print(len(out), emb.shape, "with bullets", sum(bool(t["bullets"]) for t in out))


if __name__ == "__main__":
    main()
