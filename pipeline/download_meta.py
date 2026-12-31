"""ABO listings metadata and the image_id -> path table. Skips files already present."""
from concurrent.futures import ThreadPoolExecutor

import requests

from common import BUCKET, RAW, fetch, write_atomic

FILES = [f"listings/metadata/listings_{h}.json.gz" for h in "0123456789abcdef"] + ["images/metadata/images.csv.gz"]


def get(key):
    dest = RAW / key.rsplit("/", 1)[1]
    if not dest.exists():
        write_atomic(dest, fetch(requests.Session(), f"{BUCKET}/{key}"))
    return dest.stat().st_size


if __name__ == "__main__":
    with ThreadPoolExecutor(8) as pool:
        print(len(FILES), "files,", sum(pool.map(get, FILES)) // 1_000_000, "MB")
