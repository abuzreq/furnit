# Decision log

On 2026-12-30 the author asked for all remaining decisions to be made end to end, with a record that can be revised later. **Who:** "Ahmed" chose it; "Claude" chose it on that instruction. **Cost to change** assumes the first full version is built.

## Product

| # | Decision | Who | Alternatives | Why | Cost to change |
|---|---|---|---|---|---|
| P1 | Likes and dislikes teach; saves do not | Ahmed | Saves count as a like, or as a weak like | A saved piece may be for a client | Small: one rule in the action list |
| P2 | Exercise is three adaptive grids, tap only | Ahmed | One grid then six pairs; two grids then a screen of pairs | Feels like shopping, not a quiz | Medium: pairs need a screen. The engine already accepts comparisons |
| P3 | A pick in Explore teaches nothing | Claude | A faint yes; a faint preference over its neighbours | Everything learned stays deliberate, visible and undoable. Curiosity is not taste | Small: write one more kind of action |
| P4 | 2 of every 12 Shop pieces are quiet surprises, never labelled | Claude | A dial; a "Familiar / A mix / More new" switch; a separate shelf; none | Ahmed dropped the labels and doubted the switch. A fixed share keeps surprise measurable | Small: one number |
| P5 | Surprises begin only after the first like | Claude | From the first visit | Before any like, everything is already varied | Small |
| P6 | Liked groups pieces by look: at most four groups, at least two pieces each, the rest under "Also liked" | Claude | One flat list; groups by furniture type; groups chosen by hand | Shows more than one taste without a map | Small |
| P7 | Group names come from a fixed list of look words ("pale wood", "dark metal", "rounded"), never style names | Claude | Style names; no names; a language model | Keeps the promise not to use style labels. No extra service | Small: edit the list |
| P8 | "More like this" and "Less like this" add one strong yes or no at the middle of the group | Claude | Change every piece's weight; sliders | One clear entry that undo can remove | Small |
| P9 | Disliked pieces fade, leave recommendations, and appear in a short "Disliked" strip on Liked, where they can be restored | Claude | No way back; a separate page | A mistaken tap must be recoverable | Small |
| P10 | One saved list, up to three compared, client page on the designer's own screen | Claude | Several named lists; a link for clients | A link needs access control, and several lists drift towards client projects | Medium |
| P11 | Search puts pieces the visitor may like first, among pieces that fit the request equally well. "Best match" switches it off | Ahmed (replaces Claude's "match only") | Match only; let taste outweigh the request | Useful without giving up what was asked. Measured cost: 94% to 93% correct | Small |
| P12 | One anonymous profile per browser, with "Start again" | Claude | Accounts; one shared profile | Two visitors must not train each other's shop | Medium |

## Engine

| # | Decision | Who | Alternatives | Why | Cost to change |
|---|---|---|---|---|---|
| E1 | Gaussian process over image embeddings, linear plus Matérn-5/2, in NumPy | Ahmed | Averaged vector; linear only; nearest liked piece; BoTorch | Can hold more than one taste and knows what it is unsure of | Medium |
| E2 | Marqo Ecommerce B for images and words | Ahmed | CLIP ViT-B/32; test both; SigLIP 2; MobileCLIP | Trained on shopping data | Medium: redo the embeddings (under an hour on this laptop) |
| E3 | Taste features: subtract the furniture type's average, PCA to 48 numbers, then normalise | Claude | Raw embeddings; no PCA; 24 or 96 numbers | Stops "chair or sofa" from dominating | Small: rerun one script |
| E4 | Settings: linear 0.1, Matérn 1.0, length scale 0.45 of the median distance, neutral start of -0.3. Frozen during use. (First 0.3 and 0.6; changed on the tuning half of the evaluation) | Claude | Tune per visitor; median length scale | Ten answers cannot support tuning. The median blurs tastes together | Small: one settings file |
| E5 | Evidence weights: like, dislike or tap 1. Untapped pieces share 0.5 per grid. One grid's taps total at most 3. Group correction 2 | Claude | Equal weights; ignore untapped pieces | Stops one careless grid from drowning later likes | Small: same file |
| E6 | Thompson sampling for five places in grids 2 and 3; three places for new looks | Claude | EUBO (needs pairs); most uncertain; best guess only | The method Ahmed proposed that still fits a tap-only grid | Small |
| E7 | Only the latest 150 rated pieces are used | Claude | All of them; fade by age | Keeps long sessions fast. Measured: 99 ms at 90 answers, 405 ms at 224 | Small |
| E8 | The rival is one averaged vector: liked average minus half the disliked average, on the same features and answers | Claude | Add "nearest liked piece" and linear-only as rivals | One rival for the demo. The evaluation also runs the other two | Small |

## Stack and data

| # | Decision | Who | Alternatives | Why | Cost to change |
|---|---|---|---|---|---|
| S1 | React, TypeScript, Vite, FastAPI, NumPy files, SQLite, one container | Ahmed | Next.js; Postgres with pgvector; a vector database | Smallest set that works at 4,700 pieces | Large |
| S2 | Plain CSS with shared variables; React Router; no component library | Claude | Tailwind; a component library | The approved design is small and custom | Medium |
| S3 | Data from the official ABO bucket: listings, small photos for embedding, originals resized to 400 and 900 px, then deleted | Claude | Hugging Face copy; 256 px only; all originals (118 GB) | The primary source, and sharp enough for designers | Small |
| S4 | Embeddings computed on the laptop's processor | Claude | Rented graphics card | Free. This laptop's PyTorch has no graphics support | Small |
| S5 | **Hosting: undecided, needs Ahmed.** Proposed for the first share: a Cloudflare quick tunnel from the laptop, with the video as the main thing sent | Claude (proposal) | Fly.io (paid, 2 GB machine likely); Render (paid) | Free, and no code leaves the laptop. The laptop must stay on | Small |
| S6 | Hidden comparison page at `/lab`, opened with a key from `.env` | Claude | A key combination; a separate app | Visitors cannot find it by accident | Small |

## Process

| # | Decision | Who | Alternatives | Why |
|---|---|---|---|---|
| R1 | Checkpoint 3 is delegated: the design counts as approved | Ahmed | Section-by-section approval | Speed |
| R2 | Opus 5.6 settles the major decisions; Sonnet writes the code and decides details | Ahmed | One model throughout | Speed |
| R3 | No verification until the whole slice works. The "does the model see style" check moves after it and no longer stops the build | Ahmed | Check each part | Speed. **Risk:** a weak model is found late |
| R4 | EGM's design review is skipped for now | Claude | Run it before building | Follows from R3. It can still be run on the design later |

## Details decided while building

Added by whoever builds each part: what, alternatives, why.

**Data pipeline**

| What | Alternatives | Why |
|---|---|---|
| Style words ("Modern", "Mid-Century", "Rustic") are removed from piece names | Keep listing names as they are | Names are shown and served, and the contract bans style names there |
| Headboards count as `beds`; kitchen carts as `other`; swatches, covers, loose cushions, mattresses and box springs are dropped | Drop headboards; keep everything typed as furniture | A headboard is chosen like furniture; the others are not pieces |
| Listings are joined when they share an item id or a main photo; only those with an English name are kept (4,603 pieces) | One row per listing; translate other names | No repeats and no invented text |
| Widest horizontal side is `width_cm` (beds: the shorter one); values outside plausible limits are null | Trust the listing's own width | ABO's length, width and height are inconsistent about which side is which |
| `variant_group` joins same brand and type with the same name apart from colour words, or photos with cosine above 0.975 | Names only; no grouping | Colour copies often have different names |
| First grid is picked by rule, then checked by eye (`data/first_grid_picked.json` overrides) | Hand-pick all eight | Repeatable, and weak photos can still be swapped |

**Shop front end**

| What | Alternatives | Why |
|---|---|---|
| Shop pages are fetched only when the end of the list is near; none is held in reserve. A page still on its way when a like arrives is dropped and asked for again | Fetch one page ahead | The next rows always reflect the latest like, and unshown pieces are not recorded as shown, which would skew the surprise like rate |
| Changes are sent to the server one at a time, and reads wait for them. Every first request waits for `/api/meta` | Send everything at once | A new page cannot overtake a like, and two first requests cannot create two visitor cookies |
| Back restores the Shop list, its scroll position and each Explore view; a fresh visit asks for a new feed | Always reload | Pieces already seen stay where they were |
| Explore with fewer than four directions rearranges them into a balanced layout (left and right, or a triangle) | Keep fixed corners and leave a gap | A new visitor has no "Based on your likes", so a gap would be the usual case |
| Explore shows two pieces per direction and no header below 760 px, and shrinks the drawing between 760 and 1160 px | Scroll sideways | The approved phone screen; touch targets stay at least 44 px |
| Photo searches accept JPEG, PNG and WebP up to 8 MB, checked in the browser first | Let the server refuse | A plain message without waiting for an upload; same limit as the server |
| The client page title starts as "Three chairs to consider" (or "pieces" for a mix) and the edit is kept for the browser tab | Save it on the server | No client projects in the demo |
| The lab page has no "Use the averaged vector in the shop" button | Keep the button | The API has no way to switch models |
| "Width" filter offers fixed steps (up to 60, 90, 120, 160, 200, 250 cm) | A slider | One tap, and it matches the other filters |
| The mock of the API loads only in development with `VITE_MOCK=1` or `npm run dev:mock` | Ship it behind a flag | It stays out of production builds |
| Server: Shop pages leave out pieces already liked or disliked | Keep liked pieces in the feed | Liked pieces have their own page, and the feed should show something new |
| Server: besides 4 per type in "All", at most 3 per look group on a page. Both caps relax only if a page cannot otherwise be filled; near-copies never share one | Type cap only | "Spread across types and looks" |
| Server: "Looks similar", piece pages and search compare full image embeddings, not the 48 taste features | Taste features, which ignore furniture type | Someone looking at a chair expects chairs |
| Server: "new look" grid places are drawn from the most central quarter of each look group | Farthest piece anywhere | The farthest pieces overall tend to be oddities |
| Server: a later explicit reaction, or clearing it, drops the weak "untapped" evidence for that piece | Keep both | The later answer replaces the earlier one |
| Server: a group shows its "more/less like this" state when it overlaps a correction by half or more; repeating a correction on the same pieces replaces it | Exact match only | Groups shift as likes arrive |
| Server: linear algebra limited to one thread | Library default | Small matrices; extra threads made the fit about 4 times slower on this laptop |
| Server: the tokenizer is read from the Marqo model's own cached files | Also fetch `timm/ViT-B-16-SigLIP`, which the config names | No second download |
| Server: search answers 503 with a message while the model is still loading (up to 60 s wait first) | Hold the request; 400 | It is not the visitor's mistake |
| Server: a synthetic catalogue (`server/devdata.py`, `data/dev/`) has its own database | Share `data/furnit.db` | Made-up ids never reach the real one |

**After joining the parts**

| What | Alternatives | Why |
|---|---|---|
| 543 pieces removed, leaving 4,060: room scenes, charts, placeholders, wall shelves, bath accessories, loose cushions (`pipeline/filter_photos.py`) | Keep everything; crop the furniture out of room scenes | A room scene teaches the room, not the piece. A few good pieces were lost too. The full list is in `data/cache/filtered.json` |
| Surprises are typical pieces of looks with no likes, from the half of the shop farthest from every like, most plausible first (replaces "farthest plausible piece") | Farthest piece; random piece | The farthest pieces were oddities: a glass shower shelf and a photo of a product bundle |
| Near-copies of liked or disliked pieces are left out of recommendations: same design, or same type with photo similarity above 0.93 | Show them | The first page after a like was filled with the same sofa in other sizes |
| The server sets the file type of scripts itself | Rely on Windows | Windows called them plain text, so the shop was a blank page |
| The Shop loads one page each time the visitor reaches the end | Keep loading while the end is in view | Browsers hold the end of a growing page in place, so it loaded 456 pieces from one scroll |

**Search, Explore and compare, second round**

| What | Alternatives | Why |
|---|---|---|
| Ahmed: likes and dislikes on compared pieces | Compare without them | Comparing is when a preference becomes clear |
| Ahmed: Explore has the Shop's filters | Filters in the Shop only | Lets someone look for a table that goes with a chair |
| "Not seen yet" stays with the type in the middle unless a type is chosen | Any type; related types | Ahmed saw it offer other kinds of furniture |
| With another type chosen, "Looks similar" compares looks with the furniture type taken out | Full photo match | Full matches favour tables shaped like chairs |
| Requests are read by rules, and each thing understood is shown as a removable label | A language model | No paid service, instant, and a wrong reading can be seen and undone |
| Photos, listing words and sentence meaning are searched separately and joined by rank | One of them; adding up scores | Each misses what another finds, and their scores are on different scales |
| Listing words weigh twice as much as photos when a request names something, and little when it is only about looks | Equal weights | Chosen on half the style requests, reported on the other half |
| Size, type, brand and "not ..." are firm. Colour, material and features rank: listed, then not stated, then different | Make everything firm | One piece in six has no colour group and one in four no material group, so firm rules would hide good pieces |
| If nothing fits, the least telling wish is dropped and the page says so | An empty page | Honest, and still useful |
| Reranker: ms-marco-MiniLM-L6-v2 with 8-bit weights on 24 pieces, about 180 ms | ettin rerankers (do not load here); no reranker | Fast enough. **No measured gain yet**, see [search.md](../eval/search.md) |
| Answers are fixed sentences filled from listing facts | Generated text | Cannot invent a fact |
| "Stone" as a material is ignored when it comes from the brand Stone & Beam (390 pieces) | Trust the listing | Those are sofas, not stone |
| Sizes that are impossible for the type count as not listed when searching | Trust the listing | A coffee table was listed as 13 cm high |

**Exercise and taste summary, third round**

| What | Alternatives | Why |
|---|---|---|
| The exercise keeps its mix: five plausible likes, three new looks (E6 confirmed) | Pieces that improve the top 24 most (three or all eight places); pieces that cut uncertainty most | Tested by a rule set in advance. None came out ahead; on style tastes all lost by 4 to 6 points. See [grids.md](../eval/grids.md) |
| Ahmed: visitors may keep picking after the third screen, and are told it helps. Up to 12 screens | Stop at three; no limit | Measured: five screens beat three by 4 to 6 points |
| Someone who comes back gets new pieces from the first screen and can stop at any time | Repeat the fixed first screen | Repeating it teaches nothing |
| Ahmed: the Liked page opens with a short description of the taste learned | Group names only | Says what the pieces have in common |
| The description uses fixed sentences and eight pairs of plain opposites | A language model, local or paid | Cannot invent a trait, costs nothing, and can be tested. A language model would read more naturally |
| Firm wording needs strong evidence; otherwise "lean towards ... so far" | One wording for all | Random likes earned confident claims in the first version. See [summary.md](../eval/summary.md) |

**Taste by furniture type, fourth round**

| What | Alternatives | Why |
|---|---|---|
| One shared taste stays, by the rule set in advance | A like counts 60% for other types (`SHARED = 0.6`, built and switched off) | +8.4 points when taste differs by type, but -1.03 for one material taste, where the limit was -1. **Open: Ahmed may accept the trade.** See [type_taste.md](../eval/type_taste.md) |
| Taste features stay as in E3 | Also give every type the same spread | Less type is left in them, but recommendations got worse |
| Correction to E3: subtracting the type's average leaves much of the type in. 84% of nearest neighbours are still the same type | | Found when Ahmed asked how types are handled |

**Pairing and hosting, fifth round**

| What | Alternatives | Why |
|---|---|---|
| Ahmed: keep one general taste. The type part stays built and switched off | Switch it on | Settles the open question in the fourth round |
| Ahmed: search from a chosen piece. One button on the piece page returns to the shop with the piece held in the search bar; categories and filters narrow it | A section with its own buttons on the piece page (built first, replaced); only Explore; upload the photo by hand | Designers furnish rooms, not single pieces, and the shop's filters are already familiar |
| With no category chosen, the piece's own type is left out and no surprises are mixed in | Include every type | Someone matching a sofa already has the sofa |
| The chosen piece leads the results; words narrow them. Phrases such as "that go with this couch" are ignored | Search the phrase as text | The piece already says it |
| Next to a chosen piece, the closest look comes first. "You may like first" is one tap away | Likes first, as elsewhere | The request is about the piece, not the person |
| Looks are compared with the furniture type's average removed | Raw photos; taste features | All about equal. See [pairing.md](../eval/pairing.md) |
| Hosting package holds only what the shop needs (`deploy/package.py`): no visitor data, secrets, notes or tests | Push the repository | Keeps the source and data private |
| Models are fetched when the container is built, at fixed versions | Fetch at start | Faster start; no change behind our back |
| Likes on the hosted copy are cleared when it restarts | A database service | Enough for a demo, and nothing personal is kept |

**Free hosting, online since 2026-12-30 at https://abuzreq--furnit.modal.run**

| What | Alternatives | Why |
|---|---|---|
| Ahmed: Modal, one small copy always on | See below | Private code, $30 of free compute a month, a spending cap, about $20 a month needed |
| Not chosen | Northflank free plan | $20 of free resources; 2 GB with a full processor costs $24 |
| Not chosen | Google Cloud Run | Free allowance is enough only if it sleeps, so visitors wait; more setup |
| Not chosen | Oracle free server | Enough memory, but a whole server to look after, and idle ones may be taken back |
| Not chosen | Render free plan | 512 MB of memory; we need 2 GB |
| Not chosen | Hugging Face, free account | Cannot run this privately without the $9 plan |
| Not chosen | Tunnel from the laptop | Free and needs no card, but only works while the laptop is on |

**Invitation to pick, moved 2026-12-31**

| What | Alternatives | Why |
|---|---|---|
| Ahmed: "Pick a few" sits at the top of the shop until the visitor likes something | After the first 12 pieces, as before; opening the exercise by itself | It was more than a screen down on a laptop and about five on a phone, so new visitors could miss it. Returning visitors still find it after 12 pieces |
