"""Replace the temporary webp files with resized originals. Originals are processed in memory only. Resumable."""
import io
import json
from concurrent.futures import ThreadPoolExecutor, as_completed

from PIL import Image

from common import BUCKET, CACHE, IMG, fetch, write_atomic
from download_photos import session

FULL = CACHE / "full"  # one empty marker per finished piece
Image.MAX_IMAGE_PIXELS = 200_000_000


def one(item):
    piece, path = item
    im = Image.open(io.BytesIO(fetch(session(), f"{BUCKET}/images/original/{path}")))
    im.draft("RGB", (900, 900))  # fast JPEG downscale while decoding, stays >= 900 px
    im = im.convert("RGB")
    im.thumbnail((900, 900), Image.LANCZOS)
    for side in (900, 400):
        im.thumbnail((side, side), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "WEBP", quality=82, method=4)
        write_atomic(IMG / f"{piece}_{side}.webp", buf.getvalue())
    (FULL / piece).touch()


if __name__ == "__main__":
    FULL.mkdir(exist_ok=True)
    images = json.loads((CACHE / "images.json").read_text())
    todo = [(i, p) for i, p in images.items() if not (FULL / i).exists()]
    print(len(todo), "of", len(images), "originals to fetch", flush=True)
    failed = []
    with ThreadPoolExecutor(8) as pool:
        jobs = {pool.submit(one, it): it[0] for it in todo}
        for n, job in enumerate(as_completed(jobs), 1):
            if job.exception():
                failed.append((jobs[job], repr(job.exception())))
            if n % 250 == 0:
                print(n, "of", len(jobs), flush=True)
    print("done;", len(todo) - len(failed), "ok,", len(failed), "failed", failed[:5], flush=True)
