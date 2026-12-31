# Demo notes

Running notes for the walkthrough video.

## Surprises

* 2026-12-30: The brief's main source of style labels, Bonn Furniture Styles, is no longer online. Its own paper reached only 49% style accuracy, so style names are a shaky answer key even for trained models. That supports learning from choices instead of labels.
* 2026-12-30: ABO's licence is reported as non-commercial in its paper and on AWS, but the official bucket moved to CC BY 4.0 in 2023.
* 2026-12-30: ABO has no prices, so the demo has no price filter.

* 2026-12-30: The main argument for the GP is weaker than expected. In 48 dimensions, the average of two unrelated tastes still has about 0.71 similarity to each, so one averaged vector may serve mixed tastes better than intuition suggests. This came out of an independent design review and is now the first thing to test.
* 2026-12-30: The GP refit is quick after the exercise (about 35 ms) but took 0.4 to 0.9 s at about 220 observations in a rough script.

## Decisions

Set by Ahmed on 2026-12-30:

* One personal profile per designer. Client projects are out.
* ABO, furniture only (4,728 pieces).
* Start from a pairwise Gaussian process over image embeddings, open to challenge.
* Report honestly if the simple method ties for people with one consistent style.

Checkpoint 1 approved on 2026-12-30: the approach, the stack (React, TypeScript, Vite, FastAPI, NumPy, SQLite) and the cut order in [concepts_brief.md](../concepts_brief.md). The host is still open.

## Untested claims: do not state as fact

* That the GP does better than an averaged taste vector for people with mixed tastes. Ahmed skipped the early test on 2026-12-30, so the evaluation milestone is the first evidence.
* That the image embeddings separate furniture styles.

## Interface direction, 2026-12-30

The first three layouts put the model on show, with a taste map and a live panel. Ahmed asked for a normal furniture shop instead, with the learning kept in the background, plus a radial explore mode. Details are in [interface_brief.md](designs/interface_brief.md). For the video: show what the system learned through the shop itself, and use the hidden panel only to compare the two models.

Checkpoint 2 approved on 2026-12-30: the simpler shop, now called Furnit. Liking teaches the shop; saving builds a shortlist to compare and present to a client. Details are in [interface_brief.md](designs/interface_brief.md).

## Exercise format, 2026-12-30

Three adaptive grids, tap only. Pairs were rejected because either-or questions feel like a quiz. The cost: the taste model gets no direct comparisons from the exercise, so do not sell "pairwise" as the main idea in the video.
