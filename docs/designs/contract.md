# Build contract

The single reference for the data pipeline, the server and the shop. Change it here first, then in code. Why things are this way: [design_draft.md](design_draft.md) and [decisions.md](decisions.md).

## Rules for every part

* Never write embeddings, scores, slot types ("surprise") or settings into an API response.
* Never use style names (modern, rustic, industrial and so on) in the interface or API.
* Missing values are `null`. The shop shows "Not listed".
* Nothing under `data/` is committed. No secrets in the repository.
* ABO is credited: "Furniture data and photos: Amazon Berkeley Objects, CC BY 4.0".

## Data files (made by `pipeline/`, read by `server/`)

Row order is the same in every file. `N` is the number of pieces.

| File | Contents |
|---|---|
| `data/catalogue.json` | List of N objects: `id` (ABO item id), `name` (English, tidied, at most about 60 characters), `brand` (spellings merged), `type`, `material`, `colour` (as listed, tidied), `material_group`, `colour_group`, `width_cm`, `depth_cm`, `height_cm` (numbers or null), `style_label` (evaluation only, never served), `variant_group` (same id for near-copies) |
| `data/emb.npy` | float32, N x 768, normalised. Marqo Ecommerce B, for search and similarity |
| `data/feat.npy` | float32, N x 48, normalised. Taste features: `emb` minus its type's average, PCA, normalise |
| `data/feat_meta.npz` | `type_means`, `pca_components`, `median_distance`, `look_group` (N ints, about 40 k-means groups on `feat`) |
| `data/phrases.npz` | `phrases` (about 50 look words, no style names) and `emb` (their text embeddings, normalised) |
| `data/first_grid.json` | 8 piece ids of varied looks, at most 3 of one type |
| `data/img/{id}_400.webp`, `data/img/{id}_900.webp` | Longest side 400 and 900 px |

`type` is one of: `chairs`, `sofas`, `tables`, `storage` (shelves, cabinets, dressers), `beds`, `desks`, `stools` (stools, ottomans, benches), `other`.
`colour_group`: `white`, `cream`, `grey`, `black`, `brown`, `wood`, `blue`, `green`, `red`, `pink`, `yellow`, `orange`, `purple`, `metal`, `multi`, or null.
`material_group`: `wood`, `leather`, `fabric`, `velvet`, `metal`, `glass`, `rattan`, `stone`, `plastic`, or null.

## API (FastAPI on port 8000, all under `/api`)

The visitor is identified by an HTTP-only cookie `fid`, set on the first request.

```ts
type Card = { id: string; name: string; brand: string | null; type: string; width_cm: number | null;
              img: string; img_large: string; reaction: 1 | 0 | -1; saved: boolean }
type Detail = Card & { material: string | null; colour: string | null; depth_cm: number | null; height_cm: number | null }
type Counts = { liked: number; saved: number }
```

| Method and path | Request | Response |
|---|---|---|
| GET `/api/meta` | | `{ types: {id,label,count}[], filters: {materials: string[], colours: string[], brands: {name,count}[], width: {min,max}}, counts: Counts }` |
| GET `/api/feed` | `type?, material?, colour?, brand?, width_max?, feed?, piece?` (`piece`: sort by closest look to this piece; without `type`, its own type is left out) | `{ feed: string, items: Card[] (12), has_more: boolean }`. Pass `feed` back for the next page. Every page uses the newest likes and never repeats a piece within one feed |
| GET `/api/pieces/{id}` | | `{ piece: Detail, similar: Card[] (4) }` |
| POST `/api/react` | `{ id, value: 1 \| 0 \| -1 }` | `{ counts }` |
| POST `/api/undo` | | `{ undone: boolean, counts }`. Removes the latest like, dislike, group correction or finished grid |
| POST `/api/exercise` | `{ session?: string, tapped?: string[], more?: boolean }`. An empty body starts. `more` keeps going when `can_stop` is true | `{ session, step, items: Card[] (8), can_stop: boolean, can_continue: boolean, done: false }` or `{ done: true, counts }` |
| POST `/api/search` | multipart: `text?`, `photo?`, `piece?` (id of a chosen piece; ignored when there is a photo; makes `match` the default order), `order?` (`for_you`, the default, or `match`), `ignore?` (understood keys to drop, comma separated) | `{ items: Card[] (up to 24), answer: string \| null, note: string \| null, understood: { key, label }[], order: "for_you" \| "match", can_personalise: boolean }`. Errors: 400 or 503 with `{ message }` |
| GET `/api/explore/{id}` | `per=3`, `seen=id,id`, and the Shop's filters: `type?, material?, colour?, brand?, width_max?` | `{ center: Card, directions: { key: "similar" \| "brand" \| "likes" \| "unseen", label: string, items: Card[] }[] }`. Filters apply to every direction, not to the centre. "Not seen yet" stays within the centre's type unless `type` is given. Directions with nothing to show are left out |
| GET `/api/liked` | | `{ summary: { title, sentences: string[] } \| null, groups: { id, name, items: Card[], state: 1 \| 0 \| -1 }[], others: Card[], disliked: Card[], can_undo: boolean }` |
| POST `/api/groups` | `{ item_ids: string[], value: 1 \| -1 }` | `{ counts }` |
| GET `/api/saved` | | `{ items: Detail[] }` |
| PUT, DELETE `/api/saved/{id}` | | `{ counts }` |
| POST `/api/reset` | | `{ counts }`. Deletes this visitor's actions and saves |
| GET `/api/lab` | header `X-Lab-Key` | `{ answers: number, gp: Card[] (12), average: Card[] (12) }`. 404 without the right key |
| GET `/img/{id}_{400,900}.webp` | | The photo, with long caching |

Explore labels: "Looks similar", "More from {brand}", "Based on your likes", "Not seen yet".

## Taste model

* Evidence is a list of `(winner, loser, weight)`, where either side may be the neutral piece with score 0. Likelihood: probit. Fit: Laplace.
* Kernel on `feat`: `0.1 * (x . y) + 1.0 * Matern52(distance / l)`, with `l = 0.45 * median_distance`. Prior mean -0.3. Noise 0.5.
* Weights: like, dislike, tap 1.0. Untapped pieces share 0.5 per grid. Taps in one grid total at most 3. Group correction 2.0, placed at the group's normalised average.
* Use the latest 150 rated pieces. All settings live in one file.
* Shop page of 12: 10 best guesses, spread so that no type fills more than 4 places in "All" and near-copies never share a page. 2 surprises: typical pieces of looks with no likes, from the half of the shop farthest from every like, most plausible first. Near-copies of liked or disliked pieces are left out. Before any like: pieces drawn in turn from different look groups.
* Exercise grids 2 and 3: 5 Thompson draws, 3 new looks. No taps so far: 8 new looks.
* Averaged rival: normalised liked average minus 0.5 times the disliked average, on `feat`.
* Saves are never read by the model.

## Search

Five steps, all on the server:

1. **Understand.** Rules read the words for type and kind ("coffee table"), colour, material, brand, sizes in cm, m, inches or feet ("under 200 cm", "fits a 2 m wall"), features ("swivel", "with drawers"), exclusions ("not leather") and the form of a question ("how wide is", "how many", "the lowest"). Each thing understood is shown as a removable label.
2. **Retrieve three ways.** Keywords over the listing text (BM25), words against photos (Marqo), and words against listing text (a small sentence model). A photo, when given, is a fourth list.
3. **Fuse** the lists by rank (reciprocal rank fusion), so no scores of different kinds are added up.
4. **Check and rerank.** Sizes, type, brand and exclusions are firm. Colour, material, kind and features are checked against the listing: a match goes first, an unlisted value next, a mismatch last. A cross-encoder then reads the query beside each of the best candidates.
5. **Order for the designer.** Among pieces that satisfy the request equally well, those the taste model rates higher come first. Taste never lifts a piece over one that fits the request better.

`answer` is a plain sentence made from listing facts, for questions about a count, an extreme or one named piece. `note` says when a wish was relaxed. Nothing is generated by a language model.

## Storage (SQLite, `data/furnit.db`)

* `actions(id, visitor, at, kind, payload, undone)`: kinds `react`, `grid`, `group`. The profile is always computed from this list.
* `saves(visitor, piece, at)`
* `impressions(visitor, feed, piece, place, slot, at)`: `slot` is `best`, `surprise` or `varied`.

## Shop routes

`/` Shop, `/search`, `/piece/:id`, `/explore/:id?`, `/start`, `/liked`, `/saved`, `/present?ids=`, `/lab`.
