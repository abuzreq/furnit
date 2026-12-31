"""The search models, loaded from the local Hugging Face cache only: photos and words, sentences, and a reranker."""
import io
import logging
import os
import threading
import time
import warnings

import numpy as np
from PIL import Image

from . import settings as S

# The data builder downloads the weights. Never download them here.
os.environ.setdefault("HF_HUB_OFFLINE", "1")

log = logging.getLogger("furnit.search")
_ready = threading.Event()
_lock = threading.Lock()
_model = None
_text = None      # (sentence model, reranker), or None when they are not on this machine


class BadUpload(ValueError):
    pass


class NotReady(RuntimeError):
    pass


def _load():
    global _model
    warned = False
    while True:
        try:
            import open_clip
            import torch
            from huggingface_hub import snapshot_download

            torch.set_num_threads(S.TORCH_THREADS)
            model, _, preprocess = open_clip.create_model_and_transforms(S.MODEL_ID)
            # The config names a second repository for the tokenizer. The model's own snapshot
            # holds the same tokenizer files, so read those and need nothing else.
            folder = snapshot_download(S.MODEL_ID.split(":", 1)[1], local_files_only=True)
            tokenizer = open_clip.get_tokenizer(f"local-dir:{folder}")
            model.eval()
            _model = (torch, model, preprocess, tokenizer)
            _embed("warm up", Image.new("RGB", (64, 64)))
            _load_text(torch)
            _ready.set()
            log.warning("search model ready")
            return
        except Exception as exc:  # weights not cached yet, or only partly
            if not warned:
                log.warning("search model not available yet (%s); retrying", type(exc).__name__)
                warned = True
            time.sleep(S.MODEL_RETRY_SECONDS)


def _load_text(torch):
    """Search still works without these two, with less precision."""
    global _text
    try:
        from huggingface_hub import snapshot_download
        from sentence_transformers import CrossEncoder, SentenceTransformer

        sentence = SentenceTransformer(snapshot_download(S.SENTENCE_MODEL, local_files_only=True), device="cpu")
        reader = CrossEncoder(snapshot_download(S.RERANK_MODEL, local_files_only=True), device="cpu", max_length=112)
        # 8-bit weights: about twice as fast on a processor
        reader.model = torch.quantization.quantize_dynamic(reader.model, {torch.nn.Linear}, dtype=torch.qint8)
        reader.predict([("warm up", "warm up")], show_progress_bar=False)
        _text = (sentence, reader)
    except Exception as exc:
        log.warning("text models not available (%s); searching without them", type(exc).__name__)


def embed_sentence(text):
    if not _text:
        return None
    with _lock:
        return _text[0].encode([text], normalize_embeddings=True, show_progress_bar=False)[0]


def rerank(query, documents):
    """One relevance score per document, or None."""
    if not _text:
        return None
    with _lock:
        return np.asarray(_text[1].predict([(query, d) for d in documents], batch_size=32, show_progress_bar=False), float)


def warm_up():
    threading.Thread(target=_load, daemon=True, name="search-warmup").start()


def open_photo(data):
    """Check an upload by its content and decode it, in memory only."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            img = Image.open(io.BytesIO(data), formats=["JPEG", "PNG", "WEBP"])
            if img.width * img.height > S.MAX_UPLOAD_PIXELS:
                raise BadUpload("That photo is too large. Use one under 40 megapixels.")
            img.draft("RGB", (1024, 1024))
            img.load()
            if img.mode != "RGB":
                rgba = img.convert("RGBA")
                img = Image.alpha_composite(Image.new("RGBA", rgba.size, "white"), rgba).convert("RGB")
            img.thumbnail((1024, 1024))
            return img
    except BadUpload:
        raise
    except Exception:
        raise BadUpload("That file could not be read. Use a JPEG, PNG or WebP photo.") from None


def _embed(text, photo):
    torch, model, preprocess, tokenizer = _model
    parts = []
    with _lock, torch.no_grad():
        if photo is not None:
            v = model.encode_image(preprocess(photo).unsqueeze(0))[0]
            parts.append((v / v.norm()).numpy())
        if text:
            v = model.encode_text(tokenizer([text]))[0]
            parts.append((v / v.norm()).numpy())
    total = np.sum(parts, axis=0)
    return (total / (np.linalg.norm(total) or 1.0)).astype(np.float32)


def embed(text, photo):
    if not _ready.wait(S.SEARCH_WAIT_SECONDS):
        raise NotReady
    return _embed(text, photo)
