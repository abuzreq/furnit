"""Marqo Ecommerce B: safetensors weights, config and tokenizer only."""
from huggingface_hub import snapshot_download

from common import MODEL

if __name__ == "__main__":
    print(snapshot_download(MODEL, token=False, allow_patterns=[
        "open_clip_model.safetensors", "open_clip_config.json", "config.json",
        "*token*", "spiece.model", "vocab*", "merges.txt"]))
