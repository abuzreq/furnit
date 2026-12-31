"""Small photos -> data/emb.npy (float32 N x 768, normalised, catalogue order). Resumable."""
import time

import numpy as np
import torch
from PIL import Image

import model as M
from common import CACHE, DATA, SMALL, load_catalogue

CHUNKS = CACHE / "emb"
BATCH = 32


def done():
    have = {}
    for f in sorted(CHUNKS.glob("*.npz")):
        z = np.load(f)
        have.update(zip(z["ids"].tolist(), z["emb"]))
    return have


def main():
    CHUNKS.mkdir(exist_ok=True)
    ids = [p["id"] for p in load_catalogue()]
    have = done()
    todo = [i for i in ids if i not in have]
    print(len(todo), "of", len(ids), "to embed", flush=True)
    if todo:
        model, preprocess = M.load()
        start = time.time()
        for k in range(0, len(todo), BATCH):
            batch = todo[k:k + BATCH]
            x = torch.stack([preprocess(Image.open(SMALL / f"{i}.jpg").convert("RGB")) for i in batch])
            with torch.inference_mode():
                e = model.encode_image(x, normalize=True).numpy().astype("float32")
            np.savez(CHUNKS / f"{batch[0]}.npz", ids=np.array(batch), emb=e)
            have.update(zip(batch, e))
            if k // BATCH % 10 == 0:
                n = k + len(batch)
                print(f"{n}/{len(todo)} {n / (time.time() - start):.1f} img/s", flush=True)
    np.save(DATA / "emb.npy", np.stack([have[i] for i in ids]))
    print("wrote emb.npy", len(ids), flush=True)


if __name__ == "__main__":
    main()
