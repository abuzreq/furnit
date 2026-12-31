"""Fetch the three search models while the container is built, at the exact versions used in development."""
from huggingface_hub import snapshot_download

FILES = ["open_clip_model.safetensors", "model.safetensors", "*.json", "spiece.model", "vocab.txt", "1_Pooling/*"]
for name, version in (("Marqo/marqo-ecommerce-embeddings-B", "6854090aa39b2a9d70f390d83ae9e70cf9d9004e"),
                      ("sentence-transformers/all-MiniLM-L6-v2", "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"),
                      ("cross-encoder/ms-marco-MiniLM-L6-v2", "233902d25c440f23af6f7d6e94d2946bac0bee0a")):
    # Marqo also ships the same weights for another library: leave those out
    print(snapshot_download(name, allow_patterns=FILES, ignore_patterns=["onnx/*", "openvino/*"] + (["model.safetensors"] if name.startswith("Marqo") else [])))
    assert snapshot_download(name, local_files_only=True).endswith(version), f"{name} has changed since this was tested"
