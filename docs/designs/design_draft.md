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

* **How does the exercise choose its pieces?** The earlier concept used two or three grids of eight, then six to eight adaptive pairs. The approved layout shows three grids and no pairs. Either the later grids adapt, or pairs return. *To be decided in the Technical Plan.*
* **What does a click in Explore teach?** People also click from curiosity, so it is weak evidence at best. *Technical Plan.*
* **Which image and text model?** It must fit the host's memory and answer a search within the target. *Technical Plan.*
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

### Open choices, in the order they will be decided

1. Exercise format (below).
2. Image and text model.
3. What a click in Explore teaches.
4. How surprises are mixed into the Shop.
5. How Liked groups pieces, and what "more like this" does.
6. Host.

### Choice 1: the format of "Not sure where to start?"

The first screen is the same in every option: a grid of eight pieces of varied looks, where the visitor taps any number, including none. The options differ after that.

**Option A. Three grids that adapt**

* **How it works:** the second and third grids are chosen from earlier taps. Some pieces sit near what was tapped, to sharpen the picture. Others come from looks not shown yet, so a second taste has a chance to appear.
* **For:** matches the approved layout with no new screen. Shows 24 pieces. One action to learn: tap what you like.
* **Against:** taps say "yes" or "not tapped", and "not tapped" is weak evidence. The visitor never chooses between two pieces they like. EUBO, the method proposed for choosing pairs, does not fit a grid with many taps, so a simpler rule is needed.
* **Fails when:** the visitor taps nearly everything, or nothing.

**Option B. One grid, then six pairs**

* **How it works:** after the first grid, six screens each show two pieces of the same furniture type: "Which would you rather live with?", with "Neither". Each pair is chosen from all earlier answers using EUBO. Two of the six test looks not shown yet.
* **For:** each answer is a direct comparison, which is what the taste model is built for. Shows active learning most clearly on camera, one question at a time.
* **Against:** seven screens, so approved Goal 2 (at most three) must change. Needs a pair screen, which was drawn in the first round and then dropped. Closer to the quiz feeling the author wants to avoid. Shows at most 20 pieces.
* **Fails when:** the visitor gets bored part-way, or keeps answering "Neither".

**Option C. Two grids, then one screen of pairs**

* **How it works:** the second grid adapts as in option A. The third screen shows four pairs together, each of one furniture type. The visitor picks one from each pair or skips it. EUBO chooses the pairs from both grids.
* **For:** stays within three screens. Combines broad taps with four direct comparisons. Shows up to 24 pieces.
* **Against:** two kinds of action to explain. All four pairs are chosen at once, so the second pair cannot learn from the first. Needs one new screen, and it is a long scroll on a phone. Most building work of the three.
* **Fails when:** visitors treat the pairs screen as another grid and wonder why they can pick only one of two.

**Status:** awaiting the author's decision.
