"""Measured waiting times against a running local server, with 100 likes and dislikes given."""
import io
import json
import random
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent


def main(base="http://127.0.0.1:8000"):
    random.seed(1)
    items = json.loads((ROOT / "data/catalogue.json").read_text(encoding="utf-8"))
    ids = [p["id"] for p in random.sample(items, 160)]
    c = httpx.Client(base_url=base, timeout=60)
    c.get("/api/meta")
    for k, i in enumerate(ids[:99]):
        c.post("/api/react", json={"id": i, "value": 1 if k % 3 else -1})
    words = ["dark wood desk", "round marble table under 120 cm", "how wide is the Andrews sofa?", "something calm and sculptural for a reading corner", "leather armchair, not black", "easy to clean sofa for a family with kids"]
    photo = lambda k: {"photo": ("p.webp", io.BytesIO((ROOT / f"data/img/{ids[k]}_900.webp").read_bytes()), "image/webp")}
    fresh = lambda k: c.post("/api/react", json={"id": ids[99], "value": 1 if k % 2 else -1})  # forces a new fit
    jobs = {
        "Like or dislike": (40, None, lambda k: c.post("/api/react", json={"id": ids[99], "value": 1 if k % 2 else -1})),
        "Next Shop page after a like": (40, fresh, lambda k: c.get("/api/feed")),
        "Explore step after a like": (40, fresh, lambda k: c.get(f"/api/explore/{ids[100 + k]}")),
        "Liked page": (20, None, lambda k: c.get("/api/liked")),
        "Search by words": (18, None, lambda k: c.post("/api/search", files={"text": (None, words[k % 6] + " " * (k // 6))})),
        "Search by photo": (20, None, lambda k: c.post("/api/search", files=photo(k))),
        "Search by photo and words": (20, None, lambda k: c.post("/api/search", files={**photo(20 + k), "text": (None, words[k % 6])})),
    }
    out = {}
    for name, (n, before, job) in jobs.items():
        times = []
        for k in range(n):
            if before:
                before(k)
            t = time.perf_counter()
            r = job(k)
            times.append(1000 * (time.perf_counter() - t))
            r.raise_for_status()
        times.sort()
        out[name] = {"n": n, "p50": round(times[n // 2]), "p95": round(times[min(n - 1, int(0.95 * n))])}
        print(name, out[name])
    c.post("/api/reset")
    (ROOT / "docs/eval/latency.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
