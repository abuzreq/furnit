"""emb.npy -> traits.npz: where every piece sits between plain opposites, such as light and dark.

Used for the summary on the Liked page. Scores are relative to other pieces of the same type.
"""
import numpy as np

import model as M
from common import DATA, load_catalogue

# key: (one end, other end), each a few ways of saying it
TRAITS = {
    "tone": (["pale, light-coloured furniture", "furniture in white, cream or light wood"], ["dark-coloured furniture", "furniture in black, espresso or dark wood"]),
    "warmth": (["furniture in cool grey and blue", "cool-toned furniture"], ["furniture in warm brown, tan and rust", "warm-toned furniture"]),
    "colour": (["furniture in quiet neutral colours", "beige, grey or brown furniture"], ["brightly coloured furniture", "furniture in a bold, vivid colour"]),
    "line": (["furniture with rounded, curved shapes", "furniture with soft round edges"], ["furniture with straight lines and square corners", "boxy, angular furniture"]),
    "weight": (["slender, light furniture on thin legs", "delicate, airy furniture"], ["chunky, heavy, solid furniture", "bulky, massive furniture"]),
    "detail": (["plain, simple furniture without decoration", "clean, unadorned furniture"], ["ornate furniture with carving, tufting or trim", "decorated, detailed furniture"]),
    "finish": (["smooth, sleek, polished furniture", "glossy furniture with a flawless surface"], ["weathered, rough, distressed furniture", "furniture with visible grain and worn texture"]),
    "make": (["furniture made of metal and glass", "furniture with a metal frame"], ["furniture made of natural wood, cane or leather", "furniture in natural materials"]),
}


def main():
    items = load_catalogue()
    emb = np.load(DATA / "emb.npy").astype("float32")
    kinds = np.array([p["type"] for p in items])
    net = M.load()[0]
    out = np.zeros((len(items), len(TRAITS)), "float32")
    for k, (low, high) in enumerate(TRAITS.values()):
        a, b = M.embed_text(net, low).mean(0), M.embed_text(net, high).mean(0)
        out[:, k] = emb @ (b / np.linalg.norm(b) - a / np.linalg.norm(a))
    for t in np.unique(kinds):
        rows = kinds == t
        out[rows] = (out[rows] - out[rows].mean(0)) / (out[rows].std(0) + 1e-8)
    np.savez(DATA / "traits.npz", keys=np.array(list(TRAITS)), z=out)
    print("traits", out.shape)


if __name__ == "__main__":
    main()
