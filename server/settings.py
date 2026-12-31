"""Every weight and setting in one place."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _path(name, default):
    p = Path(os.environ.get(name) or default)
    return p if p.is_absolute() else ROOT / p


DATA = _path("FURNIT_DATA", ROOT / "data")
# Synthetic data gets its own database, so made-up ids never reach the real one.
DB = _path("FURNIT_DB", ROOT / "data" / "furnit.db" if DATA == ROOT / "data" else DATA / "furnit.db")
WEB_DIST = ROOT / "web" / "dist"


def _dotenv(name):
    if name in os.environ:
        return os.environ[name]
    try:
        for line in (ROOT / ".env").read_text(encoding="utf-8-sig").splitlines():
            key, sep, value = line.partition("=")
            if sep and key.strip() == name:
                return value.strip().strip("\"'")
    except OSError:
        pass
    return ""


LAB_KEY = _dotenv("LAB_KEY")
HTTPS = os.environ.get("FURNIT_HTTPS") == "1"       # set on hosts that serve https without telling the server

# Kernel and fit (frozen during use)
LINEAR_WEIGHT = 0.1
MATERN_WEIGHT = 1.0
SHARED = 1.0                   # how much of a like counts for other furniture types; 1 means one taste for all
LENGTH_SCALE_FACTOR = 0.45     # times median_distance; both chosen on the tuning half
PRIOR_MEAN = -0.3
NOISE = 0.5
MAX_RATED = 150

# Evidence
W_REACT = 1.0
W_TAP = 1.0
W_UNTAPPED_PER_GRID = 0.5
W_TAPS_PER_GRID_MAX = 3.0
W_GROUP = 2.0

# Averaged rival
RIVAL_DISLIKE = 0.5

# Shop page
PAGE_SIZE = 12
SURPRISES = 2
MAX_PER_TYPE = 4               # in "All"
MAX_PER_LOOK = 3
NEAR_LIKED = 0.93              # leave out same-type pieces whose photo is this close to a liked one
SURPRISE_FAR = 0.5             # surprises come from this share of the shop, farthest from every like

# Exercise
GRID_SIZE = 8
GRIDS = 3                      # after this many the visitor may stop or keep picking
GRIDS_MAX = 12
THOMPSON_DRAWS = 5
GRID_MAX_PER_TYPE = 3
SHORTLIST = 400
CENTRAL_FRACTION = 0.25        # "new looks" come from the central part of each look group

# Taste summary on the Liked page
SUMMARY_MIN = 3                # likes needed before saying anything
SUMMARY_SHARE = 0.05           # best-rated share of each type that stands for what the model expects
SUMMARY_CLEAR = 0.4            # how far from the shop's average a trait must be, in standard deviations
SUMMARY_SURE, SUMMARY_LEAN = 2.6, 1.8   # and the fewer the likes, the further: this over the root of their number.
                               # Sure: said plainly. Lean: "so far". Random likes pass 'sure' about once in ten
SUMMARY_SPLIT = 0.6            # how far apart likes must be to call it "both ways"

# Liked groups
MAX_GROUPS = 4
MIN_GROUP = 2
GROUP_CUT = 0.85               # average-linkage distance, times median_distance
GROUP_MATCH = 0.5              # overlap needed to show a correction's state on a group

# Search and uploads
SEARCH_RESULTS = 24
SEARCH_DEPTH = 300             # how far down each list the fusion looks
SEARCH_CANDIDATES = 96         # kept after fusion and checks
RRF_K = 60
RRF_LOOKS, RRF_WORDS, RRF_TEXT, RRF_PHOTO = 1.0, 2.0, 0.7, 3.0      # words: chosen in evaluation/search_eval.py
LOOKS_TEXT = 0.15              # weight of the two text lists when a request is only about looks
RERANK_MODEL = "cross-encoder/ms-marco-MiniLM-L6-v2"
SENTENCE_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
RERANK_TOP = 24
RERANK_CHARS = 330
RERANK_WEIGHT = 0.5
TASTE_WITHIN = 36              # taste reorders only this many of the most relevant pieces
TASTE_WEIGHT = 0.6
MODEL_ID = "hf-hub:Marqo/marqo-ecommerce-embeddings-B"
MODEL_RETRY_SECONDS = 30
SEARCH_WAIT_SECONDS = 60
TORCH_THREADS = 2
MAX_UPLOAD_BYTES = 8 * 1024 * 1024
MAX_UPLOAD_PIXELS = 40_000_000
MAX_TEXT = 500
