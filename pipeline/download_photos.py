"""Small (256 px) main photos -> data/small/{id}.jpg, then temporary webp where no full-quality one exists."""
import io
import json
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from PIL import Image

from common import BUCKET, CACHE, IMG, SMALL, fetch, write_atomic

local = threading.local()


def session():
    if not hasattr(local, "s"):
        local.s = requests.Session()
    return local.s


def save_webp(im, piece):
    im = im.convert("RGB")
    for side in (400, 900):
        f = IMG / f"{piece}_{side}.webp"
        if f.exists():
            continue
        out = im.copy()
        out.thumbnail((side, side), Image.LANCZOS)  # never enlarges
        buf = io.BytesIO()
        out.save(buf, "WEBP", quality=82, method=4)
        write_atomic(f, buf.getvalue())


def one(item):
    piece, path = item
    dest = SMALL / f"{piece}.jpg"
    if not dest.exists():
        write_atomic(dest, fetch(session(), f"{BUCKET}/images/small/{path}"))
    save_webp(Image.open(dest), piece)


if __name__ == "__main__":
    images = json.loads((CACHE / "images.json").read_text())
    failed = []
    with ThreadPoolExecutor(24) as pool:
        jobs = {pool.submit(one, it): it[0] for it in images.items()}
        for n, job in enumerate(as_completed(jobs), 1):
            if job.exception():
                failed.append((jobs[job], repr(job.exception())))
            if n % 500 == 0:
                print(n, "of", len(jobs), flush=True)
    print("done;", len(images) - len(failed), "ok,", len(failed), "failed", failed[:5])
