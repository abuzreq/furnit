# Furnit

A furniture shop that learns your taste from what you pick, without asking you to name a style.

**[Try the demo](https://abuzreq--furnit.modal.run/start)**

![Explore: one leather chair in the middle, with pieces around it that look similar, share its brand, fit your likes, or show something not seen yet](docs/images/explore.webp)

You tap what you like, and the shop rearranges itself around your taste. You can see what it has learned and correct it, search in plain words or with a photo, or explore outwards from a single piece.

## How it learns

* **Taste** is a Gaussian process over image embeddings, so it can hold several tastes at once and knows where it is unsure.
* **Fewer dimensions.** A few dozen picks can't teach a model much about 768 numbers per photo. The average of each furniture type is subtracted, so that style counts for more than "chair or sofa", and the rest is compressed to 48 numbers with PCA.
* **Search** combines photo, word and meaning matches, then checks each result against its listing. No language model writes anything.
* **Surprises.** Two of every twelve pieces come from looks you haven't liked yet.

## Decisions and tests

The plan was reviewed with Google's Elephant-Goldfish Model, where AI reviewers with no memory of the project look for weak points. They doubted the Gaussian process would beat a simple average of the likes, so that became the main test.

* [Main test](docs/eval/results.md): a tie on the measure chosen in advance, with more good suggestions overall
* [Search](docs/eval/search.md), [choosing what to show first](docs/eval/grids.md), [taste by furniture type](docs/eval/type_taste.md), [pairing](docs/eval/pairing.md) and [describing a taste](docs/eval/summary.md)
* [Every decision](docs/designs/decisions.md), its alternatives, and the cost of changing it

All of this uses simulated shoppers and written requests. It hasn't been tested with real designers yet.

## Find your way

* `pipeline/` prepares the data, `server/` holds the shop's engine, `web/` the site, and `evaluation/` and `tests/` the checks
* [Design](docs/designs/design_draft.md), [interfaces between the parts](docs/designs/contract.md) and [notes along the way](docs/demo_notes.md)

Built with Python, FastAPI, PyTorch, NumPy, SQLite, React and TypeScript, and with Claude Code.

## Run it

Needs the files in `data/` (see `pipeline/`).

```
pip install -r requirements.txt
cd web && npm install && npm run build && cd ..
python -m uvicorn server.app:app --port 8000
```

Open http://localhost:8000. The hidden comparison page is `/lab`; its key is `LAB_KEY` in `.env` (see `.env.example`).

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

`python deploy/package.py` collects what the running shop needs into `deploy/out` (about 230 MB), ready to build as a container. The server uses about 1.6 GB of memory once the search models are loaded, 2 GB at its peak. `deploy/modal_app.py` hosts it on Modal, now at https://abuzreq--furnit.modal.run. To update it: build the front end, run `package.py`, then `.venv/Scripts/python -m modal deploy deploy/modal_app.py`. To take it offline: `.venv/Scripts/python -m modal app stop furnit`. To test it: `python -m evaluation.live_check <address>`. `deploy/Dockerfile` works for any container host. The shop answers after about 10 seconds; search needs about 45 seconds after a cold start.
