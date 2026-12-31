"""Shared paths and helpers for the Furnit data pipeline."""
import json
import os
import time
from pathlib import Path

# public model: never send a stored (possibly expired) Hugging Face token
os.environ.setdefault("HF_HUB_DISABLE_IMPLICIT_TOKEN", "1")

import requests

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RAW = DATA / "raw"          # downloaded metadata
SMALL = DATA / "small"      # 256 px main photos
IMG = DATA / "img"          # webp files served to the shop
CACHE = DATA / "cache"      # resumable intermediates
BUCKET = "https://amazon-berkeley-objects.s3.amazonaws.com"
MODEL = "Marqo/marqo-ecommerce-embeddings-B"

for d in (RAW, SMALL, IMG, CACHE):
    d.mkdir(parents=True, exist_ok=True)


def fetch(session, url, tries=5):
    for i in range(tries):
        try:
            r = session.get(url, timeout=60)
            r.raise_for_status()
            return r.content
        except requests.RequestException:
            if i == tries - 1:
                raise
            time.sleep(1.5 * 2 ** i)


def write_atomic(path, data):
    tmp = Path(str(path) + ".part")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def load_catalogue():
    return json.loads((DATA / "catalogue.json").read_text(encoding="utf-8"))
