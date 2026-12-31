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


def ask(c, text, **more):
    r = c.post("/api/search", files={k: (None, v) for k, v in {"text": text, **more}.items()})
    assert r.status_code == 200, r.text
    return r.json()
def item(i): return cat.items[cat.index[i]]


@pytest.fixture(scope="module", autouse=True)
def models():
    A.search.warm_up(); A.search.embed("x", None)


def test_search_respects_firm_requests(c):
    r = ask(c, "blue velvet sofa under 200 cm")
    assert {u["label"] for u in r["understood"]} == {"Sofas", "Blue", "Velvet", "Up to 200 cm wide"}
    for i in ids(r["items"]): assert item(i)["type"] == "sofas" and item(i)["width_cm"] <= 200
    # pieces that fit everything come first; after them, ones whose listing leaves something out
    fits = [item(i)["colour_group"] == "blue" and "velvet" in f"{item(i)['material']} {item(i)['name']}".lower() for i in ids(r["items"])]
    assert sum(fits) >= 5 and fits[:sum(fits)] == [True] * sum(fits)
    keys = {u["label"]: u["key"] for u in r["understood"]}
    wider = ask(c, "blue velvet sofa under 200 cm", ignore=keys["Up to 200 cm wide"])
    assert any((item(i)["width_cm"] or 0) > 200 for i in ids(wider["items"])) and len(wider["understood"]) == 3


def test_search_units_ranges_and_exclusions(c):
    for q, ok in {"coffee table between 90 and 120 cm wide": lambda p: 90 <= p["width_cm"] <= 120, "desk under 4 ft wide": lambda p: p["width_cm"] <= 122.5,
                  "bookcase taller than 1.5 m": lambda p: p["height_cm"] >= 149, "dresser narrower than 80cm": lambda p: p["width_cm"] <= 80,
                  "leather chair, not black": lambda p: p["colour_group"] != "black", "armchair but not Rivet": lambda p: p["brand"] != "Rivet"}.items():
        got = ids(ask(c, q)["items"]); assert len(got) >= 3, q
        for i in got: assert ok(item(i)), (q, item(i))


def test_search_storage_ottoman(c):
    r = ask(c, "storage ottoman"); assert {u["label"] for u in r["understood"]} == {"Ottomans and poufs", "With storage"}
    assert all(item(i)["type"] != "storage" for i in ids(r["items"]))


def test_search_answers_questions(c):
    assert re.search(r"\d+ to \d+ cm wide", ask(c, "How wide is the Andrews sofa?")["answer"])
    assert ask(c, "does the Andrews sofa come in grey?")["answer"].startswith("Yes")
    assert "do not list" in ask(c, "does the Andrews sofa come in pink?")["answer"]
    n = ask(c, "how many green sofas do you have"); assert n["answer"] == "We list %d pieces that fit." % sum(p["type"] == "sofas" and p["colour_group"] == "green" for p in cat.items)
    low = ask(c, "what is the lowest coffee table you have?"); h = [item(i)["height_cm"] for i in ids(low["items"])]; assert h == sorted(h) and h[0] >= 28
    assert ask(c, "purple velvet desk under 60 cm wide")["note"] and ask(c, "floor lamp")["note"]


def test_search_puts_likes_first_without_losing_relevance(c):
    c.get("/api/meta"); q = "sofa"
    plain = ask(c, q); assert not plain["can_personalise"] and plain["order"] == "match"
    for i in [p["id"] for p in cat.items if p["type"] == "chairs" and p["material_group"] == "leather" and p["colour_group"] == "brown"][:5]: react(c, i)
    mine = ask(c, q); assert mine["can_personalise"] and mine["order"] == "for_you"
    leather = lambda r: sum(item(i)["material_group"] == "leather" for i in ids(r["items"])[:8])
    assert leather(mine) > leather(plain) and all(item(i)["type"] == "sofas" for i in ids(mine["items"]))
    assert ids(ask(c, q, order="match")["items"]) == ids(plain["items"])
    # a request for the opposite of my taste is still answered as asked
    blue = ask(c, "blue velvet sofa")["items"]; assert all(item(i)["colour_group"] == "blue" for i in ids(blue)[:8])


def test_search_odd_input(c):
    for q in ["?", "...", "a", "\u0641", "the the the", "sofa " * 90, "under 5 cm", "<script>", "100% (", "[a-z]+*"]:
        r = c.post("/api/search", files={"text": (None, q)}); assert r.status_code == 200, q
        assert len(set(ids(r.json()["items"]))) == len(r.json()["items"])
    assert c.post("/api/search", files={"text": (None, " ")}).status_code == 400


def test_explore_filters_and_unseen_type(c):
    c.get("/api/meta"); i = of_type("chairs", 1, 13)[0]
    react(c, of_type("tables", 1, 3)[0])
    d = {x["key"]: ids(x["items"]) for x in c.get(f"/api/explore/{i}").json()["directions"]}
    assert d["unseen"] and all(item(k)["type"] == "chairs" for k in d["unseen"])
    r = c.get(f"/api/explore/{i}", params=dict(type="tables", width_max=100)).json()
    got = [k for x in r["directions"] for k in ids(x["items"])]
    assert r["center"]["id"] == i and got and all(item(k)["type"] == "tables" and item(k)["width_cm"] <= 100 for k in got)
    assert c.get(f"/api/explore/{i}", params=dict(type="beds", material="glass")).json()["directions"] == []


def test_exercise_can_go_on_and_resume(c):
    r = c.post("/api/exercise", json={}).json(); shown = ids(r["items"]); first = set(shown)
    for step in range(2, 6):
        assert r["can_stop"] == (r["step"] >= 3) and r["can_continue"]
        r = c.post("/api/exercise", json=dict(session=r["session"], tapped=ids(r["items"])[:2], more=True)).json()
        assert r["step"] == step and len(r["items"]) == 8
        shown += ids(r["items"])
    done = c.post("/api/exercise", json=dict(session=r["session"], tapped=ids(r["items"])[:1])).json()
    assert done["done"] and done["counts"]["liked"] == 9 and len(set(shown)) == 40
    # coming back later carries on: new pieces, and free to stop at once
    again = c.post("/api/exercise", json={}).json()
    assert again["step"] == 1 and again["can_stop"] and not set(ids(again["items"])) & set(shown)
    assert c.post("/api/exercise", json=dict(session=again["session"], tapped=[])).json()["done"]


def test_exercise_ends(c):
    r = c.post("/api/exercise", json={}).json(); n = 1
    while True:
        last = r; r = c.post("/api/exercise", json=dict(session=r["session"], tapped=[], more=True)).json()
        if r["done"]: break
        n += 1
    assert n == A.S.GRIDS_MAX and not last["can_continue"]


def test_summary_follows_taste(c):
    assert c.get("/api/liked").json()["summary"] is None
    rows = [i for i in range(cat.n) if cat.material[i] == "leather" and cat.colour[i] == "brown"]
    for i in rows[:2]: react(c, cat.items[i]["id"])
    assert c.get("/api/liked").json()["summary"] is None
    for i in rows[2:60:6]: react(c, cat.items[i]["id"])
    s = c.get("/api/liked").json()["summary"]; text = " ".join(s["sentences"])
    assert "warm" in text and "Leather runs through" in text and "cool" not in text and s["title"].startswith("What")
    k = TestClient(A.app)
    for i in [i for i in range(cat.n) if cat.colour[i] == "blue"][:80:8]: react(k, cat.items[i]["id"])
    other = " ".join(k.get("/api/liked").json()["summary"]["sentences"])
    assert "cool" in other and "warm-toned" not in other
    for w in ("model", "score", "style", "average", "%"): assert w not in (text + other).lower()


def test_likes_can_count_less_for_other_types(monkeypatch):
    rows = [i for i in range(cat.n) if cat.type[i] == "chairs" and cat.material[i] == "leather" and cat.colour[i] == "brown"][:40:5]
    p = A.taste.Profile(cat, [("react", {"id": cat.items[i]["id"], "value": 1}) for i in rows] + [("group", {"item_ids": [cat.items[i]["id"] for i in rows[:3]], "value": 1})])
    monkeypatch.setattr(A.S, "SHARED", 1.0); one = A.taste.GP(cat, p)
    monkeypatch.setattr(A.S, "SHARED", 0.6); split = A.taste.GP(cat, p)
    top = lambda g, t: np.sort(g.mean[cat.type == t])[-20:].mean()
    assert abs(top(one, "chairs") - top(split, "chairs")) < 0.05
    assert top(split, "sofas") < top(one, "sofas") - 0.03 and top(split, "sofas") > A.S.PRIOR_MEAN
    assert (split.var > 0).all() and np.isfinite(split.sample(np.arange(300), 3, np.random.default_rng(0))).all()


def test_search_from_a_chosen_piece(c):
    sofa = next(it for it in cat.items if it["type"] == "sofas" and it["material_group"] == "leather" and it["colour_group"] == "brown")
    go = lambda q="", **kw: c.post("/api/search", data={"text": q, "piece": sofa["id"], **kw})
    plain = go("tables").json(); tables = ids(plain["items"])
    assert len(tables) == 24 and all(item(i)["type"] == "tables" for i in tables) and plain["order"] == "match"
    # the piece leads, so other ways of saying the same thing change nothing
    for q in ("tables that go with this couch", "matching tables", "tables that look similar", "tables in the same style", "tables that look similar to this sofa"):
        assert ids(go(q).json()["items"]) == tables, q
    assert set(tables) != set(ids(ask(c, "tables")["items"]))
    assert all(item(i)["width_cm"] <= 70 for i in ids(go("side table under 70 cm wide").json()["items"]))
    assert sofa["id"] not in ids(go().json()["items"]) and go().status_code == 200
    assert c.post("/api/search", data={"text": "tables", "piece": "nope"}).status_code == 404
    for word, kind in (("Chairs", "chairs"), ("Storage", "storage"), ("Beds", "beds"), ("Desks", "desks"), ("Stools", "stools")):       # the buttons
        assert {item(i)["type"] for i in ids(go(word).json()["items"])} == {kind}, word
    from server.find import without_pairing_words as w
    assert w("table in matte black that looks like this") == "table in matte black" and w("low walnut table") == "low walnut table"


def test_shop_around_a_chosen_piece(c):
    sofa = next(it for it in cat.items if it["type"] == "sofas" and it["colour_group"] == "blue")
    get = lambda **kw: c.get("/api/feed", params={"piece": sofa["id"], **kw}).json()
    first = get(); second = get(feed=first["feed"])
    assert len(first["items"]) == 12 and not set(ids(first["items"])) & set(ids(second["items"]))
    assert len({item(i)["type"] for i in ids(first["items"])}) >= 3 and all(item(i)["type"] != "sofas" for i in ids(first["items"]))
    tables = get(type="tables", width_max=80); assert all(item(i)["type"] == "tables" and item(i)["width_cm"] <= 80 for i in ids(tables["items"]))
    v = cat.look_emb @ cat.look_emb[cat.index[sofa["id"]]]; got = [v[cat.index[i]] for i in ids(tables["items"])]; assert got == sorted(got, reverse=True)
    assert all(item(i)["type"] == "sofas" for i in ids(get(type="sofas")["items"])) and c.get("/api/feed?piece=nope").status_code == 404
