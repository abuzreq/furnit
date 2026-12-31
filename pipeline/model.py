"""Marqo Ecommerce B through open_clip, from the local Hugging Face cache (run download_model.py first)."""
import os

from common import MODEL

os.environ.setdefault("HF_HUB_OFFLINE", "1")

import open_clip
import torch

torch.set_num_threads(max(1, (os.cpu_count() or 4) - 4))  # leave cores free for the rest of the laptop


def load():
    model, _, preprocess = open_clip.create_model_and_transforms(f"hf-hub:{MODEL}")
    return model.eval(), preprocess


def embed_text(model, texts):
    tok = open_clip.get_tokenizer(f"hf-hub:{MODEL}")
    with torch.inference_mode():
        return model.encode_text(tok(texts), normalize=True).numpy().astype("float32")
