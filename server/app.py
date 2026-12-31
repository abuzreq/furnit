"""The Furnit API. Responses hold piece details and photos only: no scores, embeddings or slots."""
import hmac
import logging
import mimetypes
import re
import secrets
import threading
from collections import OrderedDict
from typing import List, Optional

import numpy as np
from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field
from starlette.datastructures import UploadFile
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.formparsers import MultiPartParser
from threadpoolctl import threadpool_limits

from . import choose, find, search, settings as S, taste
from .catalogue import Catalogue
from .groups import liked_groups
from .summary import summary
from .store import Store

log = logging.getLogger("furnit")
# Windows can map .js to text/plain in its registry, and browsers then refuse to run it.
for _type, _ext in (("text/javascript", ".js"), ("text/css", ".css"), ("font/woff2", ".woff2"), ("image/svg+xml", ".svg")):
    mimetypes.add_type(_type, _ext)
# The matrices here are small: extra BLAS threads only add contention (measured about 4x slower).
threadpool_limits(1, user_api="blas")
cat = Catalogue()
store = Store()
engine = find.Engine(cat)

# Uploads must stay in memory: never let the form parser spill them to a temporary file.
MAX_BODY = S.MAX_UPLOAD_BYTES + 64 * 1024
MultiPartParser.spool_max_size = MAX_BODY

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


@app.on_event("startup")
def _startup():
    search.warm_up()


# ---- errors and the visitor cookie ----

@app.exception_handler(StarletteHTTPException)
async def _http_error(request, exc):
    return JSONResponse({"message": str(exc.detail)}, status_code=exc.status_code)


@app.exception_handler(RequestValidationError)
async def _bad_request(request, exc):
    return JSONResponse({"message": "That request could not be read."}, status_code=400)


@app.middleware("http")
async def _visitor(request: Request, call_next):
    fid = request.cookies.get("fid", "")
    fresh = not re.fullmatch(r"[0-9a-f]{32}", fid)
    if fresh:
        fid = secrets.token_hex(16)
    request.state.visitor = fid
    try:
        response = await call_next(request)
    except Exception:
        log.exception("request failed")
        response = JSONResponse({"message": "Something went wrong."}, status_code=500)
    path = request.url.path
    if fresh and not path.startswith(("/img/", "/assets/")):
        response.set_cookie("fid", fid, max_age=60 * 60 * 24 * 365, httponly=True, samesite="lax", path="/",
                            secure=S.HTTPS or request.headers.get("x-forwarded-proto") == "https")
    if path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Robots-Tag"] = "noindex"          # shared by link, not for search engines
    return response


# ---- shared state ----

class _Cache:
    def __init__(self, size=64):
        self.size, self.data, self.lock = size, OrderedDict(), threading.Lock()

    def get(self, key, make):
        with self.lock:
            if key in self.data:
                self.data.move_to_end(key)
                return self.data[key]
        value = make()
        with self.lock:
            self.data[key] = value
            while len(self.data) > self.size:
                self.data.popitem(last=False)
        return value


_models = _Cache()
_feed_locks = [threading.Lock() for _ in range(16)]


class State:
    """One visitor's profile, fitted model (cached per visitor and action list) and saves."""

    def __init__(self, visitor):
        ids, actions = store.actions(visitor)
        self.visitor, self.can_undo, self._key = visitor, bool(ids), (visitor, ids)
        self.profile = taste.Profile(cat, actions)
        self.saved_rows = [cat.index[p] for p in store.saves(visitor) if p in cat.index]
        self.saved = set(self.saved_rows)

    @property
    def gp(self):
        return _models.get(self._key, lambda: taste.GP(cat, self.profile))

    def cards(self, rows):
        return [cat.card(i, self.profile.reactions, self.saved) for i in rows]

    def counts(self):
        return {"liked": len(self.profile.liked), "saved": len(self.saved_rows)}


def state(request):
    return State(request.state.visitor)


def counts(request):
    return {"counts": state(request).counts()}


def row_of(piece_id):
    i = cat.index.get(piece_id)
    if i is None:
        raise HTTPException(404, "That piece was not found.")
    return i


# ---- catalogue and recommendations ----

_META = cat.meta()


@app.get("/api/meta")
def meta(request: Request):
    return {**_META, **counts(request)}


@app.get("/api/feed")
def feed(request: Request, type: Optional[str] = None, material: Optional[str] = None,
         colour: Optional[str] = None, brand: Optional[str] = None, width_max: Optional[float] = None,
         feed: Optional[str] = None, piece: Optional[str] = None):
    visitor = request.state.visitor
    chosen = row_of(piece) if piece else None
    if not feed or not re.fullmatch(r"[0-9a-zA-Z_-]{4,40}", feed):
        feed = secrets.token_hex(8)
    with _feed_locks[hash(visitor) % len(_feed_locks)]:
        st = state(request)
        before = store.shown(visitor, feed)
        shown = {cat.index[p] for p in before if p in cat.index}
        mask = cat.mask(type, material, colour, brand, width_max)
        if chosen is not None:
            page, more = choose.pair_page(cat, st.profile, chosen, mask, shown, not type)
        else:
            gp = st.gp if st.profile.has_likes else None
            page, more = choose.feed_page(cat, st.profile, gp, mask, shown, not type, feed, len(before))
        store.add_impressions(visitor, feed, len(before), [(cat.items[i]["id"], slot) for i, slot in page])
    return {"feed": feed, "items": st.cards([i for i, _ in page]), "has_more": bool(more)}


@app.get("/api/pieces/{piece_id}")
def piece(piece_id: str, request: Request):
    i, st = row_of(piece_id), state(request)
    return {"piece": cat.detail(i, st.profile.reactions, st.saved),
            "similar": st.cards(choose.similar(cat, st.profile, i))}


@app.get("/api/explore/{piece_id}")
def explore(piece_id: str, request: Request, per: int = 3, seen: str = "", type: Optional[str] = None,
            material: Optional[str] = None, colour: Optional[str] = None, brand: Optional[str] = None,
            width_max: Optional[float] = None):
    i, st = row_of(piece_id), state(request)
    visitor = request.state.visitor
    seen_rows = [cat.index[p] for p in seen.split(",")[:500] if p in cat.index]
    before = {cat.index[p] for p in store.shown(visitor) if p in cat.index}
    gp = st.gp if st.profile.has_likes else None
    directions = choose.explore(cat, st.profile, gp, i, max(1, min(per, 6)), seen_rows, before, visitor,
                                cat.mask(type, material, colour, brand, width_max), bool(type))
    return {"center": st.cards([i])[0],
            "directions": [{"key": k, "label": label, "items": st.cards(rows)}
                           for k, label, rows in directions]}


# ---- what the visitor tells us ----

class React(BaseModel):
    id: str
    value: int = Field(ge=-1, le=1)


@app.post("/api/react")
def react(body: React, request: Request):
    row_of(body.id)
    store.add_action(request.state.visitor, "react", {"id": body.id, "value": body.value})
    return counts(request)


@app.post("/api/undo")
def undo(request: Request):
    undone = store.undo(request.state.visitor)
    return {"undone": undone, **counts(request)}


class Exercise(BaseModel):
    session: Optional[str] = Field(None, max_length=40)
    tapped: Optional[List[str]] = Field(None, max_length=S.GRID_SIZE)
    more: bool = False           # after the third screen: keep picking instead of stopping


def next_screen(request, visitor, session, step, can_stop):
    """Choose, remember and return one screen. Nothing shown in an earlier exercise comes back."""
    st = state(request)
    before = [cat.index[p] for p in store.ever_shown(visitor) if p in cat.index]
    rows = choose.grid(cat, st.profile, st.gp, before, session, step)
    store.set_grid(visitor, session, step, [cat.items[i]["id"] for i in rows])
    return {"session": session, "step": step, "items": st.cards(rows), "can_stop": can_stop,
            "can_continue": step < S.GRIDS_MAX, "done": False}


@app.post("/api/exercise")
def exercise(request: Request, body: Optional[Exercise] = None):
    visitor = request.state.visitor
    if body is None or not body.session:
        session = secrets.token_hex(8)
        if state(request).profile.rated:         # we know something already: carry on from there
            return next_screen(request, visitor, session, 1, True)
        store.set_grid(visitor, session, 1, [cat.items[i]["id"] for i in cat.first_grid])
        return {"session": session, "step": 1, "items": state(request).cards(cat.first_grid), "can_stop": False,
                "can_continue": True, "done": False}

    grids = store.grids(visitor, body.session)
    if not grids:
        raise HTTPException(400, "That exercise has ended. Please start again.")
    step, shown = grids[-1]
    if not shown:
        return {"done": True, **counts(request)}
    returning = bool(grids[0][1]) and grids[0][1] != [cat.items[i]["id"] for i in cat.first_grid]
    tapped = [p for p in dict.fromkeys(body.tapped or []) if p in shown]
    store.add_action(visitor, "grid", {"session": body.session, "step": step, "shown": shown, "tapped": tapped})
    can_stop = returning or step >= S.GRIDS
    if step >= S.GRIDS_MAX or (can_stop and not body.more):
        store.set_grid(visitor, body.session, step + 1, [])
        return {"done": True, **counts(request)}
    return next_screen(request, visitor, body.session, step + 1, returning or step + 1 >= S.GRIDS)


@app.get("/api/liked")
def liked(request: Request):
    st = state(request)
    groups, others = liked_groups(cat, st.profile)
    return {"groups": [{"id": g, "name": name, "items": st.cards(rows), "state": value}
                       for g, name, rows, value in groups],
            "others": st.cards(others), "disliked": st.cards(st.profile.disliked),
            "summary": summary(cat, st.profile, st.gp) if st.profile.liked else None, "can_undo": st.can_undo}


class Group(BaseModel):
    item_ids: List[str] = Field(min_length=1, max_length=500)
    value: int = Field(ge=-1, le=1)


@app.post("/api/groups")
def groups(body: Group, request: Request):
    ids = [p for p in dict.fromkeys(body.item_ids) if p in cat.index]
    if not ids or body.value == 0:
        raise HTTPException(400, "That request could not be read.")
    store.add_action(request.state.visitor, "group", {"item_ids": ids, "value": body.value})
    return counts(request)


# ---- saved pieces (never read by the taste model) ----

@app.get("/api/saved")
def saved(request: Request):
    st = state(request)
    return {"items": [cat.detail(i, st.profile.reactions, st.saved) for i in st.saved_rows]}


@app.put("/api/saved/{piece_id}")
def save(piece_id: str, request: Request):
    row_of(piece_id)
    store.save(request.state.visitor, piece_id)
    return counts(request)


@app.delete("/api/saved/{piece_id}")
def unsave(piece_id: str, request: Request):
    store.unsave(request.state.visitor, piece_id)
    return counts(request)


@app.post("/api/reset")
def reset(request: Request):
    store.reset(request.state.visitor)
    return counts(request)


# ---- search ----

async def _read_body(request):
    """Read at most MAX_BODY bytes, then let the form parser work from memory."""
    too_big = HTTPException(400, "That photo is too large. The limit is 8 MB.")
    length = request.headers.get("content-length", "")
    if length.isdigit() and int(length) > MAX_BODY:
        raise too_big
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_BODY:
            raise too_big
    request._body = bytes(body)


@app.post("/api/search")
async def search_pieces(request: Request):
    await _read_body(request)
    try:
        form = await request.form()
    except Exception:
        raise HTTPException(400, "That request could not be read.")
    text = form.get("text")
    text = text.strip()[:S.MAX_TEXT] if isinstance(text, str) else ""
    upload = form.get("photo")
    data = b""
    if isinstance(upload, UploadFile):
        data = await upload.read()
        if len(data) > S.MAX_UPLOAD_BYTES:
            raise HTTPException(400, "That photo is too large. The limit is 8 MB.")
    piece = form.get("piece")
    piece = row_of(piece) if isinstance(piece, str) and piece and not data else None      # a photo replaces the piece
    if not text and not data and piece is None:
        raise HTTPException(400, "Add a few words or a photo.")

    # next to a chosen piece, the closest look comes first unless asked otherwise
    order = form.get("order")
    order = order if order in ("match", "for_you") else "for_you" if piece is None else "match"
    ignore = form.get("ignore")
    ignore = set(ignore[:600].split(",")) if isinstance(ignore, str) else set()

    def run():
        st = state(request)
        liking = st.gp.mean if st.profile.has_likes else None
        try:
            photo = search.open_photo(data) if data else None
            found = find.find(engine, text, photo, ignore, liking, order, piece=piece)
        except search.BadUpload as exc:
            raise HTTPException(400, str(exc))
        except search.NotReady:
            raise HTTPException(503, "Search is still starting. Try again in a moment.")
        return {"items": st.cards(found.pop("rows")), **found}

    return await run_in_threadpool(run)


# ---- hidden comparison panel ----

@app.get("/api/lab")
def lab(request: Request):
    key = request.headers.get("x-lab-key", "")
    if not S.LAB_KEY or not hmac.compare_digest(key.encode(), S.LAB_KEY.encode()):
        raise HTTPException(404, "Not Found")
    st = state(request)

    def top(scores):
        rows = np.flatnonzero(~np.isin(np.arange(cat.n), list(st.profile.reactions)))
        picker = choose.Picker(cat)
        picker.fill(rows[np.argsort(-scores[rows], kind="stable")][:200], S.PAGE_SIZE)
        return st.cards(picker.rows)

    answers = len(st.profile.rated) + len(st.profile.groups)
    if not answers:
        return {"answers": 0, "gp": [], "average": []}
    return {"answers": answers, "gp": top(st.gp.mean), "average": top(taste.rival_scores(cat, st.profile))}


# ---- photos and the built front end ----

@app.get("/img/{name}")
def image(name: str):
    match = re.fullmatch(r"(.+)_(400|900)\.webp", name)
    if not match or match.group(1) not in cat.index:
        raise HTTPException(404, "Not Found")
    path = cat.folder / "img" / name
    if not path.is_file():
        raise HTTPException(404, "Not Found")
    return FileResponse(path, media_type="image/webp",
                        headers={"Cache-Control": "public, max-age=31536000, immutable"})


SHOP_ROUTES = re.compile(r"(search|start|liked|saved|present|lab|explore(/[^/]+)?|piece/[^/]+)?/?")


@app.get("/{path:path}")
def front_end(path: str):
    dist = S.WEB_DIST.resolve()
    if dist.is_dir() and path.split("/")[0] != "api":
        target = (dist / path).resolve()
        if path and target.is_relative_to(dist) and target.is_file() and target.suffix != ".map":
            return FileResponse(target)
        if SHOP_ROUTES.fullmatch(path) and (dist / "index.html").is_file():
            return FileResponse(dist / "index.html", headers={"Cache-Control": "no-cache"})
    raise HTTPException(404, "Not Found")
