"""Collect only what the running shop needs into deploy/out. No secrets, visitor data, notes, tests or raw data.

Usage: python deploy/package.py      (build the front end first: cd web && npm run build)
"""
import shutil
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "deploy" / "out"
DATA = ["catalogue.json", "emb.npy", "feat.npy", "feat_meta.npz", "phrases.npz", "traits.npz", "text.json", "text_emb.npy", "first_grid.json"]

if __name__ == "__main__":
    import json
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "data").mkdir(parents=True)
    (OUT / "server").mkdir()
    for f in (ROOT / "server").glob("*.py"):
        if f.name != "devdata.py":
            shutil.copy(f, OUT / "server")
    shutil.copytree(ROOT / "web" / "dist", OUT / "web" / "dist")
    for f in DATA:
        shutil.copy(ROOT / "data" / f, OUT / "data")
    for f in ("Dockerfile", "README.md", "requirements.txt", "models.py"):
        shutil.copy(ROOT / "deploy" / f, OUT)
    ids = [p["id"] for p in json.loads((ROOT / "data" / "catalogue.json").read_text(encoding="utf-8"))]
    with tarfile.open(OUT / "photos.tar", "w") as tar:
        for i in ids:
            for size in (400, 900):
                tar.add(ROOT / "data" / "img" / f"{i}_{size}.webp", f"img/{i}_{size}.webp")
    files = [p for p in OUT.rglob("*") if p.is_file()]
    print(len(files), "files,", round(sum(p.stat().st_size for p in files) / 1e6), "MB")
    for p in sorted(files):
        print(" ", p.relative_to(OUT).as_posix())
