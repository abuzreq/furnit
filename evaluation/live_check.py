"""Walk through a hosted copy as a new visitor, and check that nothing private can be reached.

Usage: python -m evaluation.live_check https://address
"""
import sys
import time

import httpx

BASE = sys.argv[1].rstrip("/")
ok = True


def check(name, good, note=""):
    global ok
    ok &= bool(good)
    print("ok  " if good else "FAIL", name, note)


with httpx.Client(base_url=BASE, timeout=90, follow_redirects=True) as c:
    t = time.time(); r = c.get("/"); check("shop page", r.status_code == 200 and "Furnit" in r.text, f"{time.time() - t:.2f} s")
    for path in [p.split('"')[0] for p in r.text.split('src="')[1:] + r.text.split('href="')[1:] if p.startswith("/assets")]:
        check(path[:40], c.get(path).status_code == 200)
    r = c.get("/api/meta"); check("catalogue", sum(x["count"] for x in r.json()["types"]) == 4060)
    check("cookie is secure", any(k.name == "fid" and k.secure for k in c.cookies.jar))
    t = time.time(); r = c.post("/api/search", data={"text": "calm bedroom chair"}); check("first search", r.status_code == 200 and r.json()["items"], f"{time.time() - t:.2f} s")
    ex = c.post("/api/exercise", json={}).json()
    for _ in range(3):
        ex = c.post("/api/exercise", json={"session": ex["session"], "tapped": [x["id"] for x in ex["items"][:2]]}).json()
    check("exercise is remembered", c.get("/api/meta").json()["counts"]["liked"] == 6)
    times = {}
    for name, call in {"shop page of pieces": lambda: c.get("/api/feed"), "word search": lambda: c.post("/api/search", data={"text": "blue velvet sofa under 220 cm"}),
                       "liked": lambda: c.get("/api/liked")}.items():
        took = []
        for _ in range(5):
            t = time.time(); r = call(); took.append(time.time() - t)
        times[name] = r; check(name, r.status_code == 200, f"typical {sorted(took)[2]:.2f} s")
    sofa = times["word search"].json()["items"][0]
    r = c.get("/api/feed", params={"piece": sofa["id"], "type": "tables"}).json(); check("pairing", len(r["items"]) == 12 and all(x["type"] == "tables" for x in r["items"]))
    img = c.get(sofa["img_large"]); check("photo", img.headers["content-type"] == "image/webp")
    r = c.post("/api/search", data={"order": "match"}, files={"photo": ("p.webp", img.content, "image/webp")}); check("photo search", r.status_code == 200 and sofa["id"] in [x["id"] for x in r.json()["items"]][:3])
    with httpx.Client(base_url=BASE, timeout=30) as other:
        check("visitors are separate", other.get("/api/meta").json()["counts"]["liked"] == 0)
    for path in ("/server/app.py", "/.env", "/data/catalogue.json", "/data/furnit.db", "/openapi.json", "/docs", "/api/lab", "/modal_app.py", "/%2e%2e/server/app.py"):
        check("private: " + path, c.get(path).status_code == 404)
    c.post("/api/reset")
print("ALL GOOD" if ok else "SOMETHING FAILED")
