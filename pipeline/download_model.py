"""Marqo Ecommerce B and the two small text models for search: weights, config and tokenizer only."""
from huggingface_hub import snapshot_download

from common import MODEL

if __name__ == "__main__":
    print(snapshot_download(MODEL, token=False, allow_patterns=[
        "open_clip_model.safetensors", "open_clip_config.json", "config.json",
        "*token*", "spiece.model", "vocab*", "merges.txt"]))
    for name in ("sentence-transformers/all-MiniLM-L6-v2", "cross-encoder/ms-marco-MiniLM-L6-v2"):
        print(snapshot_download(name, token=False, allow_patterns=[
            "model.safetensors", "*.json", "vocab.txt", "1_Pooling/*"], ignore_patterns=["onnx/*", "openvino/*"]))
