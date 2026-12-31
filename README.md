# Furnit

A small furniture shop that learns one designer's taste from what they pick, never from style labels.

## Run it

Needs the files in `data/` (see `pipeline/`).

```
pip install -r requirements.txt
cd web && npm install && npm run build && cd ..
python -m uvicorn server.app:app --port 8000
```

Open http://localhost:8000. The hidden comparison page is `/lab`; its key is `LAB_KEY` in `.env` (see `.env.example`).

## Find your way

* `docs/designs/decisions.md`: every decision, its alternatives, and the cost of changing it
* `docs/designs/design_draft.md`, `docs/designs/contract.md`: the design and the interfaces
* `docs/eval/results.md`: what was measured, including what did not work out; `search.md`, `pairing.md`, `grids.md`, `summary.md` and `type_taste.md` beside it cover search, the exercise, the taste summary and taste by furniture type
* `docs/video_script.md`, `docs/demo_notes.md`: the walkthrough
* `pipeline/`, `server/`, `web/`, `evaluation/`, `tests/`: the code

## Rebuild the data

```
python pipeline/download_meta.py
python pipeline/download_model.py
python -X utf8 pipeline/build_catalogue.py
python pipeline/download_photos.py
python pipeline/download_originals.py
python pipeline/embed.py
python -X utf8 pipeline/filter_photos.py
python -X utf8 pipeline/build_features.py
python -X utf8 pipeline/build_text.py
python -X utf8 pipeline/build_traits.py
```

Furniture data and photos: Amazon Berkeley Objects, CC BY 4.0.

## Hosting

`python deploy/package.py` collects what the running shop needs into `deploy/out` (about 230 MB), ready to build as a container. The server uses about 1.6 GB of memory once the search models are loaded, 2 GB at its peak. `deploy/modal_app.py` hosts it on Modal, now at https://abuzreq--furnit.modal.run. To update it: build the front end, run `package.py`, then `.venv/Scripts/modal deploy deploy/modal_app.py`. To take it offline: `.venv/Scripts/modal app stop furnit`. To test it: `python -m evaluation.live_check <address>`. `deploy/Dockerfile` works for any container host. The shop answers after about 10 seconds; search needs about 45 seconds after a cold start.
