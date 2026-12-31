"""Host the shop on Modal. The code stays private; only the web address is public.

First: cd web && npm run build, then python deploy/package.py
Then:  modal deploy deploy/modal_app.py      (address: https://<workspace>--furnit.modal.run)
"""
from pathlib import Path

import modal

HERE = Path(__file__).resolve().parent
image = modal.Image.debian_slim(python_version="3.11")
if modal.is_local():
    image = (
        image.pip_install_from_requirements(str(HERE / "requirements.txt"))
        .env({"HF_HOME": "/models", "PYTHONUNBUFFERED": "1"})
        .add_local_file(str(HERE / "models.py"), "/build/models.py", copy=True)
        .run_commands("python /build/models.py")
        .add_local_dir(str(HERE / "out"), "/app", copy=True, ignore=["Dockerfile", "README.md", "models.py", "requirements.txt"])
        .run_commands("tar -xf /app/photos.tar -C /app/data && rm /app/photos.tar")
        # visitors' likes live here and are cleared when the host restarts
        .env({"HF_HUB_OFFLINE": "1", "FURNIT_DB": "/tmp/furnit.db", "FURNIT_HTTPS": "1"})
    )
app = modal.App("furnit", image=image)


# One copy, always on: likes are kept in that copy, and search is ready for the first visitor.
# About $20 a month at rest, inside the $30 of free credit. Set min_containers=0 to let it sleep.
@app.function(cpu=0.25, memory=2048, min_containers=1, max_containers=1, scaledown_window=1200, timeout=600)
@modal.concurrent(max_inputs=100)
@modal.asgi_app(label="furnit")
def web():
    import sys

    sys.path.insert(0, "/app")
    from server.app import app as shop

    return shop
