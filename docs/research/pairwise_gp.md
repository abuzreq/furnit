# Pairwise Gaussian process: use cases, fit and challenges

2026-12-30. Checks Ahmed's proposed preference model against what the product has to do. Claim marks: [S] from a search summary, [M] measured on Ahmed's laptop, [J] reasoning.

## Requirements set by Ahmed

* One personal taste profile per designer. No client or project profiles.
* 3 to 5 hours to build, in one run, phase by phase, once the specs are final. The demo is to be shared on 2026-12-31.
* ABO only, filtered to furniture. Removing lamps, light fixtures and mirrors leaves **4,728 pieces with distinct main images** (some colour variants probably remain): chairs 1,541, sofas 921, tables 709, stools 344, ottomans 335, shelves 203, cabinets 146, desks 128, beds 119, other furniture 95, dressers 70, benches 69, bed frames 48.
* If the simple baseline ties for people with one consistent style, the video says so. The claim under test is that the main engine does better on mixed tastes.
* If time runs short, cut search, filters and product pages before the exercise, live profile, surprise dial or comparison.

## The proposal

A pairwise Gaussian process (GP) over L2-normalised image embeddings, with one shared length scale and a sum of two kernels (linear plus Matérn-5/2), optional PCA, and pairs chosen by EUBO or Thompson sampling. The aim is to let the embeddings supply the features and keep the learning simple.

In plain terms: each piece has an unknown appeal score. Similar-looking pieces get similar scores. Each choice says one score is higher than another. The model keeps a best guess and an uncertainty for every piece.

## Use cases and fit

| # | Use case | Fit | Why, and what is needed |
|---|---|---|---|
| 1 | Learn from the 8 to 11 answers the exercise gives, with no history | Good | Built for few, relative answers |
| 2 | Hold separate tastes | Good, with a condition | The Matérn part can form several peaks; the linear part cannot. If the length scale is too long, the peaks merge |
| 3 | Pick the next pair | Good | EUBO favours pairs where at least one is likely to appeal, so it avoids two ugly pieces |
| 4 | Rank the browsing feed | Good | Thompson sampling uses the same model |
| 5 | Learn from likes, saves and skips | **Partial** | A like is not a comparison. See challenge 1 |
| 6 | Surprise | **Partial** | Uncertainty finds unfamiliar pieces, but also irrelevant ones. Needs a minimum plausible appeal |
| 7 | Show and correct the profile | **Partial** | Each piece's score comes from the model, so pieces on the map can be coloured by it. The map itself is a 2D approximation. Reasons in words do not come from the model. See challenge 5 |
| 8 | Different taste by category, such as industrial tables with soft sofas | **Partial** | One shared taste is assumed. A category term could be added later |
| 9 | Taste that changes over time | **Partial** | No sense of time by itself. Old choices need less weight |
| 10 | "More like this" on a product | Not needed | Nearest embeddings do this directly |
| 11 | Filters and hard limits, such as width under 80 cm | Not suitable | Belongs in the query, before ranking |
| 12 | Learning from other designers | Not covered | Each profile starts from nothing. Collaborative GPs exist (Houlsby 2012, Khan 2014) [S] and are a next step with real users |
| 13 | Millions of products | Not alone | A vector index fetches candidates and the GP ranks them |

**Verdict:** it serves the exercise and ranking (1 to 4) well, which is the core of the demo. It needs specific additions for 5 to 9. It should not be asked to do 10 to 13.

## Challenges to the proposal

1. **Comparisons alone have no zero.** They say A beats B, never that A is liked. "Neither", likes, skips and the heatmap all need a neutral point. Fix: add one imaginary reference piece with appeal fixed at zero. A like becomes "beats the reference", "neither" becomes "reference beats both". Everything then uses the same comparison rule.
2. **Normalise after centring, not before.** Raw embeddings from these models sit close together, so most pieces look alike to the kernel. Subtract the category average, apply PCA, then L2-normalise. On normalised vectors distances run only from 0 to 2, so the length scale should be searched from about 0.3 to 1.0 times the median distance between pieces. *Corrected after review: at the median itself, typical pairs still correlate at 0.52, which blurs separate tastes together.*
3. **Do not tune the kernel from about 10 answers.** There is too little data, and the scores would jump between clicks. Fix the length scale and the balance between the two kernels offline with simulated users, then freeze them. Recent work found that sensible length-scale assumptions, rather than exotic models, are what make standard GPs work in high dimensions [S]. This supports the proposal's simplicity.
4. **EUBO looks for the best piece, not the whole taste.** It can settle on the first taste it finds and miss the second. The opening grids must cover the catalogue, and at least one or two later pairs should test an unexplored area. EUBO for pairs and Thompson sampling for the feed are complements, not alternatives.
5. **It cannot explain itself.** Traits must be read off afterwards by comparing high- and low-scoring pieces along named directions. A correction such as "less rustic" can enter as a few artificial comparisons, with a visible undo.
6. **A grid pick is not seven independent facts.** One pick from 8 becomes 7 comparisons that share one decision, so each should carry less than full weight. In favour of grids: the qEUBO paper reports a substantial benefit from asking about more than two options at once [S].
7. **It slows down as history grows.** See below.

## Timing check

Throwaway, unoptimised NumPy script on random clustered vectors: 4,728 pieces, 48 dimensions, median of 12 runs [M]. Total covers refitting, scoring every piece and choosing the next pair.

| Observations | Distinct pieces rated | Total, median | Total, 95th percentile |
|---|---|---|---|
| 22 | 30 | 35 ms | 49 ms |
| 90 | 120 | 99 ms | 112 ms |
| 224 | 300 | 405 ms | 883 ms |
| 449 | 500 | 748 ms | 2,308 ms |

* The exercise is fast enough. Long browsing sessions are not.
* Start each refit from the last answer, keep only about 100 to 150 influential pieces, and let the like button respond before the model finishes.
* Sampling all 4,728 pieces together is wasteful: that covariance alone took 1.1 s and 179 MB. Sample from a shortlist of about 400.
* With 12 runs, the 95th percentile is close to the single slowest run.
* This measures speed only. It says nothing about accuracy.

## Consequences for the plan

* **Build the GP in NumPy rather than adding BoTorch.** The model is about 100 lines, Ahmed can explain each one, and BoTorch is not installed. BoTorch's `PairwiseGP` remains a useful cross-check.
* **Stack: move from Postgres to the smallest option.** With 3 to 5 hours and 4,728 pieces, use React, TypeScript, Vite, FastAPI, NumPy arrays and SQLite, in one container. This replaces the earlier recommendation of pgvector. Say in the video that pgvector is the growth path.
* **Embedding choice:** PyTorch 2.8 and OpenCLIP 3.3 are installed already. OpenCLIP can load both CLIP and SigLIP-family models, so a small comparison is possible without new tooling.
* **Images:** fetch only the 4,728 small images needed (256 px), one by one, rather than the 3.3 GB archive.
* **Style labels for simulated users:** chairs, sofas and tables have at least 1,081 usable labels: transitional 326, modern 257, mid-century 151, industrial 120, contemporary 82, rustic 76, traditional 27, glam 23, classic 16, Scandinavian 3. These include marketplace repeats.
* **Sharing the demo tomorrow needs a host.** None is chosen, and deployment needs Ahmed's approval.

## Baselines

* **Main baseline:** averaged taste vector with random selection.
* **Free second comparison:** the same GP with the Matérn part switched off, which is a Bayesian linear model. It shows whether the local part earns its place.

## Sources

* [qEUBO](https://proceedings.mlr.press/v206/astudillo23a.html), Astudillo et al. 2023
* [Preference exploration, original EUBO](https://arxiv.org/abs/2203.11382), Lin et al. 2022
* [Vanilla Bayesian Optimization Performs Great in High Dimensions](https://proceedings.mlr.press/v235/hvarfner24a.html), Hvarfner et al. 2024
* [BoTorch PairwiseGP](https://botorch.readthedocs.io/en/stable/_modules/botorch/models/pairwise_gp.html), based on Chu and Ghahramani 2005
* [Tutorial on learning from preferences and choices with GPs](https://arxiv.org/abs/2403.11782)
* [Collaborative GPs for preference learning](https://neurips.cc/virtual/2012/poster/3422), Houlsby et al. 2012, and [Khan et al. 2014](https://infoscience.epfl.ch/record/196605/files/khan14.pdf)
