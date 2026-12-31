# How to learn furniture taste from visual choices

Research notes for Checkpoint 1, 2026-12-30. Dataset findings are in [datasets.md](datasets.md).

**Updated the same day:** Ahmed specified the model, a 3 to 5 hour build and a furniture-only catalogue. Where this file and [pairwise_gp.md](pairwise_gp.md) differ, including on the stack, the newer file applies.

**How far to trust each claim:** [R] read in the paper's text. [S] taken from a search summary or slides, so check it before quoting it in the video. [J] my own reasoning, not evidence.

## Recommendation

| Part | Primary engine | Baseline |
|---|---|---|
| Exercise | Two or three grids of 8 ("tap what you'd live with"), then 6 to 8 adaptive pairs with a "neither" option | The same screens, with images chosen at random within each category |
| Representation | Image embeddings, centred per furniture category, reduced to about 32 to 64 dimensions | Same |
| Profile | Gaussian process over the embeddings, trained on choices | One averaged taste vector (Rocchio) |
| Mixed tastes | Several peaks in the same model, grouped into visible taste clusters | None: everything is averaged |
| What to show | Most informative pairs in the exercise, Thompson sampling while browsing | Nearest to the taste vector |
| Surprise | A dial that reserves slots for unfamiliar pieces the model still finds plausible | None |

The central bet is that people have several tastes at once, and one average lands between them. Someone who likes both industrial and rustic pieces should not be shown the midpoint. **Review found this bet weaker than it sounds:** in 48 dimensions the average of two unrelated tastes still has about 0.71 similarity to each, so it may serve both reasonably well. It has to be tested, not assumed.

## A. Ways to ask

"Most bits" is the theoretical ceiling per action (log2 of the possible answers). Real answers carry less. The other columns are judgements [J] unless cited.

| Method | Most bits | Effort | Negative signal | Role |
|---|---|---|---|---|
| Like / pass swipe | 1 | Low, but repetitive | Clear, but the standard drifts as people go | Rejected as the main exercise |
| Pair | 1, or 1.6 with "neither" | Low | Relative. "Neither" is a real no | **Second stage** |
| Best of a grid of 8 | 3 | Low | Weak: not picked is not disliked | **First stage** |
| Ranking a small set | 4.6 for 4 items | High | Good | Rejected: feels like work |
| Image sliders | Varies | Medium | Good, by direction | **Profile correction**, not onboarding |
| Embedding map | Varies | Medium to high | Poor | **Profile view**, not onboarding |
| "Like this, but warmer" | Varies | Low | Good, by direction | Same controls as the sliders |
| Likes, saves, skips | Under 1 | None | Skips are ambiguous | **Ongoing learning** |
| Chat correction | Varies | Medium | Good | Deferred, see below |

What the evidence says:

* **Grids suit visual exploration.** Sequential Gallery models a grid pick as "chosen beats everything else shown". In its study, 5 of 6 people were satisfied within 15 rounds, at about 14.8 seconds per four-click round, and rated the grid 6.5 out of 7 for inspiration [S, extracted summary of the paper]. The study is small and is about photo editing, not shopping.
* **Choosing feels easier than rating.** Graus and Willemsen (2015) found that picking from sets took less perceived effort than rating items. Part of the extra satisfaction came from showing popular items. A 2025 thesis found choice-based input slower [S].
* **Skips are noisy.** FeedRec treats skipped items as possibly relevant. Other work separates quick skips from slow ones [S].

So a seen-but-skipped piece counts as a weak no with a small, capped weight. Dwell time is logged but does not train the model.

## B. Ways to learn

### Representation

One 2026 preprint reports style retrieval on WikiArt paintings: CLIP ViT-L 58.4, SigLIP 58.5, DINOv2 40.0, and CSD (a style-specific model) 63.1 [S]. The suggested reason is that DINOv2's training teaches it to ignore changes in appearance.

This is evidence about paintings, not furniture on white backgrounds, so **the choice should be measured, not assumed**. In Milestone 2, embed the same pieces with SigLIP 2, OpenCLIP and DINOv2. For each piece, check how often its nearest neighbours *within the same category* share its style label. My prediction is that SigLIP 2 or OpenCLIP wins. Both also support text, which the trait names need.

Subtracting each category's average embedding should stop "chair versus sofa" from dominating. Checking that needs neighbours *across* categories (are a rustic chair's nearest tables rustic?), because centring does not change distances within one category.

### Profile model

| Model | Mixed tastes | Knows what it doesn't know | Learns from choices | Explainable | Cost at this scale |
|---|---|---|---|---|---|
| Rocchio average | No | No | Indirectly | Easy | Trivial |
| Logistic or Bradley-Terry utility | No, one direction | No | Yes | Good | Trivial |
| Bayesian linear | No, one direction | Yes | Yes | Good | Trivial |
| **Gaussian process** | Yes | Yes | Yes | Through examples and clusters | Small: a few hundred choices, 5,749 pieces |
| Mixture of separate models | Yes | Yes | Awkward: which taste made this choice? | Good | Small |

**Why a Gaussian process.** It can hold several peaks, it reports uncertainty (needed to pick useful questions), and its output can be drawn directly as the map's heatmap. Its usual weakness, cost growing with the number of observations, does not matter at a few hundred choices. Combining a linear and a local (RBF) kernel lets it learn broad trends as well as separate pockets.

**The strongest argument against it.** With only 10 to 20 choices, a linear model may be just as accurate and easier to explain. I found no direct comparison on image embeddings. The linear kernel alone *is* the Bayesian linear model, so the evaluation can switch the local part off and report the result. If linear wins for single-taste users, that is a finding worth showing.

**Precedent for several tastes.** Pinterest's PinnerSage groups a user's actions with Ward clustering, represents each group by a real item, and fades old actions over time. Against a single-embedding system, its online test reported +4% homefeed volume and +20% shopping volume [S, extracted summary of the paper]. Its successor, PinnerFormer, returned to a single learned embedding [S], but that relies on training data from a very large user base, which this demo lacks.

### What to show

* **Exercise:** the first grid is a spread of cluster centres across the catalogue. Later pairs maximise expected information, but only among pieces the model thinks the user might like. Without that limit, the most informative pair is often two ugly pieces.
* **Browsing:** Thompson sampling. Draw one plausible version of the user's taste and rank by it. Exploration then fades by itself as the model becomes sure. LinUCB was rejected because it adds a parameter to tune and assumes a linear model.
* **Cold start:** cluster centres are enough at this size. MAP-Elites would give a grid that is diverse along named visual axes, and it connects to Ahmed's published work. It is a good extension, but not needed first.

### Variety and surprise

* **Variety:** MMR re-ranking, which has one understandable setting. DPP is more principled about whole sets, but I found no user study showing that people prefer its results [S].
* **Surprise** needs three things: far from what the user has seen, uncertain to the model, and still plausibly liked. The dial sets how many slots go to such pieces. Each is logged as a surprise, so its like rate can be compared with ordinary picks.

### One profile, several signals

| Signal | Treated as | Relative weight (starting guess [J]) |
|---|---|---|
| Pair choice | Chosen beats other | 1.0 |
| Grid pick | Chosen beats each unpicked | 1.0 in total, shared across the unpicked |
| "Neither" | Both below the neutral level | 1.0 |
| Save | Above neutral | 1.0 |
| Like | Above neutral | 0.7 |
| Seen and skipped | Slightly below neutral | 0.1, capped per session |

Older browsing signals fade. Exercise answers and explicit corrections fade more slowly.

## The assistant

**Recommendation: leave the chat assistant out of the first version.** Most of its value is "less rustic", which trait controls can provide directly: each trait is a direction in the embedding space, named with the model's text side and shown as a strip of images. That is instant, needs no paid service, and does not turn the tool back into words. An assistant can sit on top of the same controls later.

## Evaluation risks to design around

1. **Circular scoring.** If personas are defined with the same embedding the engine uses, the engine wins by construction. Personas must come from seller style labels, not from CLIP's opinion of style.
2. **Few labels.** ABO has at least 1,247 usable labels, uneven across styles. That supports personas for modern, transitional, mid-century, industrial, contemporary and rustic, but not Scandinavian or farmhouse.
3. **Simulated people are too consistent.** Add random "wrong" choices at several rates and report all of them.
4. **Simulation is not enjoyment.** Whether the exercise is fun needs a few real people, even five.

## Candidate stacks

All three use Python with FastAPI for the engine, because the model code is Python and must stay on the server. Embeddings and the 2D map are computed once, offline, on the laptop's RTX 3060 (6 GB). Profile updates run on CPU.

| | 1. One database (recommended) | 2. Closest to Scour's scale | 3. Smallest |
|---|---|---|---|
| Front end | React, TypeScript, Vite | Next.js, TypeScript | React, TypeScript, Vite |
| Vectors | Postgres with pgvector | Qdrant | NumPy array in memory |
| Profiles and logs | Same Postgres | Separate Postgres | SQLite |
| Moving parts | 2 | 4 | 1 |
| For | One store for products, vectors, profiles and logs. Scour names pgvector | Clear path to millions of items | Fastest to build and cheapest to host |
| Against | Needs Docker locally | Two databases and a second server for 5,749 items | Says nothing about production |

With 5,749 pieces, the engine can score the whole catalogue in memory under any of the three. The database is there for storage, filtering and a credible growth path, **not** for speed, and the video should say that plainly. At Scour's scale, each taste cluster would fetch candidates through the vector index and the Gaussian process would rank only those.

## Rejected, in one line each

* **Swiping as the main exercise:** one bit per action, and it feels like a dating app rather than a design tool.
* **One taste vector as the main model:** averages conflicting tastes into something nobody chose. Kept as the baseline.
* **Style labels as the profile:** Scour asked for visual learning, and even trained classifiers disagree with style labels about half the time on Bonn.
* **Deep recommendation models:** they need many users' histories. This demo starts with none.
* **Dwell time as training data:** cannot separate interest from confusion or a phone call.
* **Qdrant or Pinecone now:** an extra service with no benefit at this size.
* **Bonn as the answer key:** unavailable, and noisy.

## Sources

* [Sequential Gallery](https://arxiv.org/abs/2005.04107), Koyama et al. 2020
* [PinnerSage](https://arxiv.org/abs/2007.03634), Pal et al. 2020, and [PinnerFormer](https://arxiv.org/abs/2205.04507)
* [StyleDecoupler](https://arxiv.org/abs/2601.17697), 2026 preprint, for the embedding comparison
* [Choice-based preference elicitation](https://ceur-ws.org/Vol-1679/paper4.pdf), Graus and Willemsen, and a [2025 TU Wien thesis](https://repositum.tuwien.at/handle/20.500.12708/216555)
* [Towards Conversational Recommender Systems](https://www.microsoft.com/en-us/research/publication/towards-conversational-recommender-systems/), Christakopoulou et al. 2016, on explore-exploit strategies for new users
* [MultiBO](https://arxiv.org/abs/2602.02388), 2026, Gaussian process learning from picking several of K images
* [FeedRec](https://arxiv.org/abs/2102.04903) and [skip timing in micro-video](https://arxiv.org/abs/2504.03107), on skips
* [Diversification survey](https://arxiv.org/abs/2212.14464), on MMR and DPP
* [Learning Style Compatibility for Furniture](https://arxiv.org/abs/1812.03570), Aggarwal et al. 2018
