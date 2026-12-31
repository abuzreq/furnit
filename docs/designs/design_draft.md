# Furnit: a furniture shop that learns one designer's taste

* **Author:** Ahmed Abuzuraiq
* **Status:** Draft
* **Date:** 2026-12-30

Section status: Overview, Goals and Journeys were approved by the author on 2026-12-30. The Technical Plan is in progress. The other sections are not written yet.

---

## Overview

Furnit is a demo furniture shop for one professional designer. It looks and works like an ordinary online catalogue: browse, search, open a piece, save it, compare it. While the designer shops, it learns their taste from what they like and dislike, and changes what it shows next. It never asks them to name a style.

It is built for a job application to Scour, a furniture search engine for designers, and is to be shared on 2026-12-31 with a walkthrough video of 5 to 10 minutes. The catalogue is about 4,700 furniture pieces from Amazon Berkeley Objects (ABO), a public dataset.

Two actions look alike but do different jobs:

* **Like and dislike** teach Furnit the designer's personal taste.
* **Save** puts a piece on a shortlist to compare and show a client. It teaches Furnit nothing, because a piece saved for a client may not be the designer's own taste.

## The Problem

Designers often know a piece is right when they see it, but struggle to put the reason into words. Shops ask for words anyway: a style filter, a search term, a questionnaire. This fails in three ways.

1. **Style names are unreliable.** In one published study, the best trained model matched seller style labels only 49% of the time across 17 styles. Shoppers and sellers do not share one meaning for "transitional".
2. **People can have more than one taste.** Someone may like both warm mid-century wood and dark industrial steel. A system that averages the two may favour pieces in between and serve one of them badly. **This is a hypothesis.** An early calculation suggests an average may cope better than expected, so the evaluation must test it.
3. **Recommendations narrow over time.** Showing only what matches past likes hides pieces the designer would have been glad to find.

There is also a practical limit. A new visitor has no history, and will give perhaps ten answers before losing patience.

## Goals

| # | Goal | How we will know |
|---|---|---|
| 1 | **It feels like a normal shop.** | A visitor can browse, search, open, save and compare pieces without any explanation, and without ever using the taste exercise. No screen shows a taste map, a score or model terms. |
| 2 | **It learns from a short exercise.** | "Not sure where to start?" takes at most three screens. Every screen after the first is chosen using the earlier answers. It can be skipped, and reopened later. |
| 3 | **It keeps learning while shopping.** | A like or dislike changes the recommended pieces that have not been shown yet. Pieces already on screen stay where they are. |
| 4 | **The effect of a like can be seen.** | After a like in the Shop, the next rows to load differ from what they would have been. This must be easy to show on camera. |
| 5 | **It leaves room for surprise.** | A few recommended pieces come from outside the known taste, with no label. The server records which ones, so their like rate can be compared with the rest. |
| 6 | **The designer can see and correct what was learned.** | Liked groups pieces by look. "More like this", "Less like this" and undo each change later recommendations. A dislike can be taken back. |
| 7 | **Search works by words, by photo, or by both.** | Each returns furniture ranked by match. An uploaded photo is used for that search and is not kept. |
| 8 | **Explore leads somewhere new at each step.** | From any piece, the visitor can move in four directions: looks similar, more from this brand, based on your likes, not seen yet. Back retraces the path. |
| 9 | **Saving is a separate job from liking.** | Up to three saved pieces can be compared side by side and shown on a clean client page. A test proves that saving changes no recommendation. |
| 10 | **Two approaches are compared fairly.** | The main model and a simple average receive the same recorded answers. The rule for a win, a tie or a loss is written down before the results are seen, and the result is reported whichever way it falls. |
| 11 | **It feels quick.** | The like button responds at once, without waiting for the server. Targets: new recommendations within 0.5 s and search within 2 s, for 95% of requests, on the chosen host with up to 100 likes and dislikes. These are targets, not measurements. |
| 12 | **The engine stays private.** | Learning, ranking and choosing what to show happen on the server only. The browser never receives image embeddings, model settings or taste scores. No source code is public. |

## Non-Goals

* **Client profiles.** Saved is one shortlist, not a separate taste for each client.
* **A shareable client link.** The client page is shown on the designer's own screen. A link would need access control.
* **Buying, prices or stock.** The dataset has no prices, and the demo will not invent them.
* **Lighting, mirrors and other non-furniture.**
* **Accounts and passwords.** Each browser gets its own anonymous profile, with a way to start again.
* **Learning from other designers.** Every profile starts from nothing.
* **A separate taste for each furniture type.** One taste is assumed across chairs, tables and the rest. This is a known limit.
* **Taste maps, heatmaps and trait sliders.** The build brief asked for the map and heatmap. The author replaced them with a simpler interface at Checkpoint 2.
* **Proof about real people.** Simulated shoppers can only show how the models behave on simulated tastes.

## Open Questions

* **What does a click in Explore teach?** People also click from curiosity, so it is weak evidence at best. *Technical Plan.*
* **Which image and text model?** It must fit the host's memory and answer a search within the target. *Technical Plan, choice 2.*
* **Which host?** Checkpoint 3. The live search model needs more memory than first planned.

## Critical User Journeys

### Journey 1: a first visit without the exercise

* **Given** a new visitor with no history.
* **When** they open the Shop, choose a category and scroll.
* **Then** they see a varied selection of that category. Nothing blocks them, and nothing claims to know their taste.

### Journey 2: not sure where to start

* **Given** a visitor who opens "Not sure where to start?".
* **When** they tap any pieces they would live with, or none, on up to three screens.
* **Then** they return to a Shop ordered by those answers, and Liked shows the pieces they tapped.

### Journey 3: learning while shopping

* **Given** a visitor browsing the Shop.
* **When** they like one piece and dislike another.
* **Then** both icons change at once, the disliked piece fades, and the next rows to load reflect both. Undoing either restores the earlier recommendations.

### Journey 4: search with a photo and words

* **Given** a visitor with a photo of a sofa.
* **When** they upload it and add "in lighter wood".
* **Then** they see matching furniture. The photo is discarded after the search. An unsupported or oversized file gives a plain message.

### Journey 5: explore from one piece

* **Given** a visitor on a piece they find interesting.
* **When** they choose "Explore from this piece" and pick a smaller piece from the edge.
* **Then** that piece moves to the middle with new pieces around it. Back returns to the previous one. A direction with too few pieces is hidden.

### Journey 6: compare and present to a client

* **Given** a designer with several saved pieces.
* **When** they tick up to three, compare them, and choose "Present to client".
* **Then** they see the pieces side by side, with "Not listed" wherever the dataset has no value, and then a clean page without shop controls. Their recommendations have not changed.

### Journey 7: correct what was learned

* **Given** a designer whose Liked page shows a group that is not really their taste.
* **When** they choose "Less like this".
* **Then** later recommendations contain fewer such pieces, and undo restores the earlier state.

### Journey 8: the comparison, for the video

* **Given** the author, using a hidden panel that visitors cannot find by accident.
* **When** they switch between the main model and the simple average.
* **Then** both rank the same catalogue from the same answers, side by side. The panel is labelled as an illustration, and points to the evaluation for evidence.

## Technical Plan

*In progress. "Settled" lists what the author has already decided. Each open choice is put to the author in turn, and the rest of the plan is written from the answers.*

### Settled

| Part | Decision |
|---|---|
| Front end | React and TypeScript, built with Vite. It draws screens and calls the server. It holds no learning or ranking logic |
| Server | Python with FastAPI, in one container that also serves the built front end |
| Storage | SQLite for actions and saved pieces. The catalogue and its image embeddings are plain files loaded into memory at start |
| Catalogue | ABO, furniture only, about 4,700 pieces |
| Taste model | A pairwise Gaussian process over image embeddings, written in NumPy. Every piece has an unknown appeal score, similar-looking pieces have similar scores, and each answer says one score is higher than another. An imaginary neutral piece fixed at zero gives "like" and "none of these" a meaning |
| Model settings | Chosen once, before the demo runs, on simulated shoppers. Never re-tuned from one visitor's few answers |
| Simple rival | One averaged taste vector, given the same recorded answers |
| Source of truth | An ordered list of each visitor's actions. The taste profile is always computed from it, so undo and corrections are entries in the list, not edits to the past |
| Saves | Kept in a separate table that the taste model never reads |
| Exercise | Three grids of eight that adapt. Tap only, with no either-or questions |

### How the parts fit together

```text
Before the demo runs, once, on the laptop
  ABO listings + photos -> keep furniture -> remove repeats -> image embeddings -> catalogue files

While the demo runs
  Browser (React)
     |  like, dislike, exercise answers        |  save, remove       |  words, photo
     v                                         v                     v
  FastAPI server
     action list (SQLite)                saved list (SQLite)    image and text model
          |                                    |                     |
     taste model  <- catalogue files           |                 nearest pieces
          |                                    |                     |
     choose what to show                  compare, client page       |
          |                                                          |
          +-------------> piece details and photos only <------------+
                          (no scores, embeddings or settings)
```

### The exercise: "Not sure where to start?"

Decided by the author on 2026-12-30: three grids that adapt, tap only. (Options B, one grid then six pairs, and C, two grids then a screen of pairs, were rejected by the author. They move to Alternatives Considered.)

**Grid 1** is the same for everyone and is prepared before the demo runs. The catalogue is divided into groups of similar looks, and eight pieces are taken from eight different groups. A person checks the set by eye.

**Grids 2 and 3** are chosen when the visitor presses Next:

* **Five "follow" places.** The taste model is unsure after so few answers, so several versions of the visitor's taste fit what they tapped. The server draws five of these versions at random and takes the best piece from each. This is Thompson sampling. If the visitor has two tastes, different draws can land on different ones.
* **Three "new look" places.** Each is a piece as unlike as possible to everything already shown. This gives a second taste a chance to appear.
* **Rules for every grid:** no repeats, no near-copies of a piece already shown, and at most three pieces of one furniture type.

**What the taps mean to the model**

| Visitor's action | Evidence |
|---|---|
| Taps a piece | That piece beats the neutral piece |
| Leaves a piece untapped | Weak evidence that the neutral piece beats it. All untapped pieces in one grid share a single small weight |
| Taps nothing on a grid | Only the weak evidence above. The next grid shows eight new looks |
| Taps nearly everything | The total weight of one grid is capped, so it cannot drown out later likes |
| Leaves part-way | Finished grids count. The unfinished grid does not |

The split of five and three, the weights and the cap are starting values. They are set on simulated shoppers before the demo runs, then frozen.

**What this choice costs**

* **The model gets no direct comparisons from the exercise.** Taps and likes both say "better than neutral" or "worse than neutral". The mathematics is unchanged, but in practice the pairwise model now behaves like a yes-or-no model of taste. The video should not present "pairwise" as the main idea unless some other action supplies comparisons.
* **EUBO is no longer used.** It chooses pairs, and there are no pairs. Thompson sampling, the other method the author proposed, takes over.
* **Strength of liking is not captured.** Someone who loves one tapped piece and merely accepts another looks the same to the model.

### Open choices, in the order they will be decided

1. ~~Exercise format~~: decided, above.
2. **Image and text model** (below).
3. What a click in Explore teaches.
4. How surprises are mixed into the Shop.
5. How Liked groups pieces, and what "more like this" does.
6. Host.

### Choice 2: the image and text model

One model must turn photos and words into comparable lists of numbers (embeddings). Taste learning, search, "looks similar" and Explore all depend on it. It also runs live on the server, because photos and descriptions arrive while people shop.

Measured on the author's laptop on 2026-12-30, processor only, limited to 2 threads, using untrained copies. This shows speed and memory. **It says nothing about quality.** A rented server may be slower.

| Model | Licence | One photo | One description | Memory for the whole process | Download |
|---|---|---|---|---|---|
| CLIP ViT-B/32 (LAION) | MIT | 0.12 s | 0.07 s | 1.0 GB | None: already on the laptop, and loads offline |
| Marqo Ecommerce B | Apache 2.0 | 0.32 s | 0.13 s | 1.2 GB | 0.8 GB |
| SigLIP 2 B/16 | Apache 2.0 | 0.31 s | 0.13 s | 1.9 GB | 1.5 GB |
| MobileCLIP S2 | Apple's own model licence | 0.20 s | 0.07 s | 0.8 GB | 0.4 GB |

The Marqo row was measured on ViT-B-16-SigLIP, which has the same number of parameters. All of them meet the 2 s search target on this laptop. SigLIP 2 is set aside for its memory, and MobileCLIP for its licence. Either can be brought back.

**Option A. CLIP ViT-B/32**

* **How it works:** a general model trained on web images and captions, used as it is.
* **For:** the smallest and fastest of the usable models, and no download. Widely used, so easy to explain.
* **Against:** it reads photos in coarse patches, so fine detail such as cane or carving may be lost. It was not trained for products.
* **Fails when:** two pieces differ only in fine detail, or a description is very specific.

**Option B. Marqo Ecommerce B**

* **How it works:** a SigLIP model trained further on shopping data.
* **For:** its makers report that it finds the right Amazon product from a description more often than the SigLIP model of the same size: 80% against 65% within the first ten results.
* **Against:** those figures come from the makers. Its training data may include Amazon products like ours. It was trained to match products to their titles, which may favour what a piece *is* over how it *looks*, and taste depends on looks. Nearly three times slower on photos than option A.
* **Fails when:** it groups pieces by type and brand wording, not by style.

**Option C. Test both, then keep one**

* **How it works:** prepare the catalogue with both models during the data milestone. Score each on whether a piece's nearest neighbours *of a different furniture type* share its seller style label, using half of the labelled pieces. The other half is kept for the final evaluation. If the scores are within an agreed margin, keep the smaller model.
* **For:** replaces a guess with evidence, and also answers the untested question of whether embeddings see style at all. Gives the video a real result.
* **Against:** needs the 0.8 GB download and extra build time. Seller labels are few and noisy, so the result may be too close to call.
* **Fails when:** neither model beats chance, which would leave the choice open and weaken the whole approach.

**Status:** awaiting the author's decision.
