"""End-to-end rules of Furnit, run against the real catalogue with a throwaway database."""
import json, os, re, tempfile, time
from pathlib import Path

os.environ["FURNIT_DB"] = str(Path(tempfile.mkdtemp()) / "test.db")
os.environ["LAB_KEY"] = "test-key"

import numpy as np
import pytest
from fastapi.testclient import TestClient

from server import app as A, choose, settings as S, taste

cat = A.cat
STYLE = re.compile(r"\b(modern|contemporary|transitional|mid-?century|industrial|rustic|traditional|glam|scandinavian|farmhouse|classic)\b", re.I)


@pytest.fixture
def c():
    return TestClient(A.app)


def ids(cards): return [x["id"] for x in cards]
def react(c, i, v=1): return c.post("/api/react", json=dict(id=i, value=v))
def pages(c, n=3, **q):
    out, feed = [], None
    for _ in range(n):
        r = c.get("/api/feed", params={**q, **({"feed": feed} if feed else {})}).json()
        feed = r["feed"]; out.append(r["items"])
    return out, feed
def actions(c): return A.store.actions(c.cookies["fid"])[1]
def gp_mean(c): return taste.GP(cat, taste.Profile(cat, actions(c))).mean
def of_type(t, n, seed=0):
    rows = [i for i in range(cat.n) if cat.type[i] == t]
    return [cat.items[i]["id"] for i in np.random.default_rng(seed).permutation(rows)[:n]]


def test_first_visit_is_varied_and_never_repeats(c):
    ps, _ = pages(c, 4)
    allids = [i for p in ps for i in ids(p)]
    assert [len(p) for p in ps] == [12] * 4 and len(set(allids)) == 48
    for p in ps:
        assert len({x["type"] for x in p}) >= 3
        v = [cat.variant[cat.index[i]] for i in ids(p)]
        assert len(set(v)) == len(v), "near-copies on one page"


def test_like_changes_only_later_pages_and_saving_changes_nothing(c):
    c.get("/api/meta")
    likes = of_type("chairs", 3)
    for i in likes: react(c, i)
    before = gp_mean(c)
    prof = taste.Profile(cat, actions(c))
    page = lambda: choose.feed_page(cat, prof, taste.GP(cat, prof), np.ones(cat.n, bool), set(), True, "same-feed", 0)[0]
    p1 = page()
    for i in of_type("sofas", 6): assert c.put(f"/api/saved/{i}").status_code == 200
    assert c.get("/api/meta").json()["counts"]["saved"] == 6
    assert np.array_equal(before, gp_mean(c))
    prof = taste.Profile(cat, actions(c))
    assert p1 == page()
    react(c, of_type("beds", 1)[0])
    prof = taste.Profile(cat, actions(c))
    assert p1 != page()


def test_like_raises_and_dislike_lowers_similar_pieces(c):
    c.get("/api/meta")
    a, b = cat.index[of_type("chairs", 1, 1)[0]], cat.index[of_type("tables", 1, 2)[0]]
    base = gp_mean(c)
    react(c, cat.items[a]["id"]); react(c, cat.items[b]["id"], -1)
    m = gp_mean(c)
    near = lambda i: np.argsort(-(cat.feat @ cat.feat[i]))[1:11]
    assert m[a] > base[a] and m[near(a)].mean() > base[near(a)].mean()
    assert m[b] < base[b] and m[near(b)].mean() < base[near(b)].mean()


def test_undo_restores_exactly(c):
    c.get("/api/meta")
    x, y = of_type("chairs", 2, 3)
    react(c, x); before = gp_mean(c)
    react(c, y, -1); react(c, x, -1)
    assert c.post("/api/undo").json()["undone"] and c.post("/api/undo").json()["undone"]
    assert np.array_equal(before, gp_mean(c))
    c.post("/api/undo")
    assert not c.post("/api/undo").json()["undone"]


def test_disliked_pieces_leave_and_can_return(c):
    c.get("/api/meta")
    react(c, of_type("chairs", 1, 4)[0]); d = of_type("chairs", 1, 5)[0]; react(c, d, -1)
    seen = [i for p in pages(c, 5)[0] for i in ids(p)]
    assert d not in seen
    assert ids(c.get("/api/liked").json()["disliked"]) == [d]
    react(c, d, 0)
    assert c.get("/api/liked").json()["disliked"] == []


def test_surprises_two_per_page_after_first_like(c):
    pages(c, 1); react(c, of_type("chairs", 1, 6)[0]); _, feed = pages(c, 3)
    slots = A.store._query("SELECT place/12, slot, count(*) FROM impressions WHERE visitor=? AND feed=? GROUP BY 1,2", (c.cookies["fid"], feed))
    assert sorted(slots) == [(p, s, n) for p in range(3) for s, n in (("best", 10), ("surprise", 2))]


@pytest.mark.parametrize("taps", [0, 3, 8])
def test_exercise_three_grids(c, taps):
    r = c.post("/api/exercise", json={}).json(); shown = []
    for step in (1, 2, 3):
        assert r["step"] == step and len(r["items"]) == 8 and not r["done"]
        t = [x["type"] for x in r["items"]]; assert max(map(t.count, t)) <= 3
        assert not set(shown) & set(ids(r["items"])); shown += ids(r["items"])
        r = c.post("/api/exercise", json=dict(session=r["session"], tapped=ids(r["items"])[:taps])).json()
    assert r["done"] and r["counts"]["liked"] == 3 * taps
    v = [cat.variant[cat.index[i]] for i in shown]; assert len(set(v)) == 24


def test_later_grids_depend_on_taps(c):
    out = []
    for pick in (slice(0, 2), slice(4, 6)):
        k = TestClient(A.app); r = k.post("/api/exercise", json={}).json()
        out.append(set(ids(k.post("/api/exercise", json=dict(session=r["session"], tapped=ids(r["items"])[pick])).json()["items"])))
    assert out[0] != out[1]


def test_group_corrections(c):
    c.get("/api/meta")
    seed = cat.index[of_type("chairs", 1, 7)[0]]
    near = [cat.items[i]["id"] for i in np.argsort(-(cat.feat @ cat.feat[seed]))[:4]]
    for i in near: react(c, i)
    g = c.get("/api/liked").json()["groups"]; assert g and set(ids(g[0]["items"])) <= set(near)
    before = gp_mean(c); look = np.argsort(-(cat.feat @ cat.feat[seed]))[5:25]
    c.post("/api/groups", json=dict(item_ids=ids(g[0]["items"]), value=-1)); less = gp_mean(c)
    assert less[look].mean() < before[look].mean()
    c.post("/api/undo"); assert np.array_equal(before, gp_mean(c))
    c.post("/api/groups", json=dict(item_ids=ids(g[0]["items"]), value=1)); assert gp_mean(c)[look].mean() > before[look].mean()


def test_explore_directions(c):
    c.get("/api/meta"); i = of_type("storage", 1, 8)[0]
    keys = [d["key"] for d in c.get(f"/api/explore/{i}").json()["directions"]]; assert "likes" not in keys
    before = len(actions(c)); d0 = of_type("storage", 1, 9)[0]
    react(c, of_type("chairs", 1, 9)[0]); react(c, d0, -1)
    r = c.get(f"/api/explore/{i}").json(); assert {d["key"] for d in r["directions"]} == {"similar", "brand", "likes", "unseen"}
    allp = [x for d in r["directions"] for x in ids(d["items"])]
    assert len(set(allp)) == len(allp) and i not in allp and d0 not in allp
    assert len(actions(c)) == before + 2, "Explore must teach nothing"


def test_two_visitors_are_separate(c):
    c.get("/api/meta"); other = TestClient(A.app); other.get("/api/meta")
    react(c, of_type("chairs", 1)[0])
    assert other.get("/api/meta").json()["counts"]["liked"] == 0
    assert c.post("/api/reset").json()["counts"] == dict(liked=0, saved=0) and actions(c) == []


def test_filters(c):
    f = c.get("/api/meta").json()["filters"]
    for q, col, val in [("material", "material_group", f["materials"][0]), ("colour", "colour_group", f["colours"][0]), ("brand", "brand", f["brands"][0]["name"])]:
        got = c.get("/api/feed", params={q: val}).json()["items"]; assert got
        assert all(cat.items[cat.index[i]][col] == val for i in ids(got))
    assert all(x["width_cm"] <= 60 for x in c.get("/api/feed", params=dict(width_max=60)).json()["items"])


def test_nothing_private_leaks(c):
    i = of_type("sofas", 1)[0]; c.get("/api/meta"); react(c, i)
    texts = [c.get(u).text for u in ("/api/meta", "/api/feed", f"/api/pieces/{i}", f"/api/explore/{i}", "/api/liked", "/api/saved")]
    lab = c.get("/api/lab", headers={"X-Lab-Key": "test-key"}); assert lab.status_code == 200 and len(lab.json()["gp"]) == 12
    for t in texts + [lab.text]:
        assert not re.search(r'"(slot|score|emb|feat|style_label|variant_group|weight|mean)"|surprise', t)
    names = [x["name"] for x in cat.items]; bad = [n for n in names if STYLE.search(n)]
    assert not bad, bad[:5]
    for u in ("/docs", "/redoc", "/openapi.json", "/api/lab", "/img/../catalogue.json", "/img/..%2Fcatalogue_400.webp", "/.env", "/data/catalogue.json", "/server/taste.py"):
        assert c.get(u).status_code == 404, u


def test_speed_with_100_reactions(c):
    c.get("/api/meta"); got = [cat.items[i]["id"] for i in np.random.default_rng(1).permutation(cat.n)[:101]]
    for k, i in enumerate(got[:100]): react(c, i, 1 if k % 3 else -1)
    times = []
    for k in range(20):
        react(c, got[100], 1 if k % 2 else -1); t = time.perf_counter(); assert c.get("/api/feed").status_code == 200; times.append(time.perf_counter() - t)
    print("feed p50 %.0f ms, p95 %.0f ms" % (np.median(times) * 1e3, np.percentile(times, 95) * 1e3))
    assert np.percentile(times, 95) < 0.5


def test_built_shop_can_run_in_a_browser(c):
    if not (S.WEB_DIST / "index.html").is_file():
        pytest.skip("web/dist is not built")
    for route in ("/", "/start", "/explore", "/piece/x", "/present"):
        html = c.get(route); assert html.status_code == 200 and "text/html" in html.headers["content-type"]
    for path in re.findall(r'(?:src|href)="(/assets/[^"]+)"', html.text):
        kind = c.get(path).headers["content-type"]
        assert kind.startswith("text/javascript" if path.endswith(".js") else "text/css"), (path, kind)


def test_near_copies_of_likes_are_not_recommended(c):
    c.get("/api/meta"); liked = of_type("sofas", 3, 11)
    for i in liked: react(c, i)
    rows = [cat.index[i] for i in liked]; near = choose.near_copies(cat, rows)
    assert not any(near[cat.index[i]] for p in pages(c, 4)[0] for i in ids(p))


def test_surprises_are_typical_pieces_of_other_looks(c):
    c.get("/api/meta"); liked = of_type("chairs", 3, 12)
    for i in liked: react(c, i)
    _, feed = pages(c, 3)
    got = [cat.index[r[0]] for r in A.store._query("SELECT piece FROM impressions WHERE visitor=? AND feed=? AND slot='surprise'", (c.cookies["fid"], feed))]
    assert len(got) == 6 and set(got) <= set(cat.central.tolist())
    assert not {cat.look[i] for i in got} & {cat.look[cat.index[i]] for i in liked}


def test_names_and_pictures_are_clean():
    assert not [x["name"] for x in cat.items if re.search(r"&\w*;?|^(from|by|brand of) amazon", x["name"].replace(" & ", " "), re.I)][:5]
    assert not [x["name"] for x in cat.items if re.search(r"suction|shower", x["name"], re.I)]
