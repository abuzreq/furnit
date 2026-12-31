# Evaluation results

Run on 2026-12-30. Numbers: [results.json](results.json), [latency.json](latency.json). Rerun: `python -m evaluation.evaluate test`, then `python -m evaluation.charts`.

**Result: a tie, by the rule written before the run.** For shoppers with two tastes, the Gaussian process put 1.0 point more of the less-served taste in its top 24 than the averaged vector did (after 32 answers). It needed 3 points to win.

![The lead against the bar set in advance](verdict.png)

## What it does show

* **More good recommendations overall.** For two-taste shoppers after 32 answers, 53.9% of the top 24 fit either taste, against 49.1% for the averaged vector: +4.8 points, 95% interval 3.7 to 5.9. This was not the measure chosen in advance, so treat it as a lead to follow, not a win.
* **The lead grows with use:** +1.3 points after 8 answers, +6.9 after 64. The averaged vector stops improving after about 32 answers.
* **The simplest strong rival is close.** "Nearest liked piece" matches the Gaussian process on the less-served taste up to 32 answers.
* **Adaptive grids help a little.** After three grids, 56.4% of recommendations fit, against 53.5% with random grids: +2.9 points, interval 0.6 to 5.3. For the less-served taste the difference is not clear.
* **The image model sees style, faintly.** Among a piece's five nearest pieces of another furniture type, 33% share its seller style label; chance is 18%. When the brand must also differ, it is 24% against 17%.

![Share of recommendations that fit](accuracy.png)

## Surprises

Simulated shoppers liked 32% of surprises, against 34% of random pieces. With one taste it was 7% against 17%. This is expected: surprises come from looks without likes, and a simulated shopper only ever likes its own styles. **It says nothing about whether real people enjoy them.** The server records which pieces were surprises, so a real like rate can be read once people use the shop.

## Speed

On the laptop, against the running server, with 100 likes and dislikes given.

| Action | Typical | 95% within | Target |
|---|---|---|---|
| Like or dislike | 7 ms | 8 ms | |
| Next Shop page after a like | 45 ms | 48 ms | 500 ms |
| Explore step after a like | 44 ms | 46 ms | 500 ms |
| Search by words, questions included | 280 ms | 576 ms | 2,000 ms |
| Search by photo | 338 ms | 451 ms | 2,000 ms |
| Search by photo and words | 601 ms | 809 ms | 2,000 ms |

One visitor at a time, no internet in between.

How well the search finds things: [search.md](search.md).

## How it was done

* 1,162 pieces have a usable seller style label, sorted into seven styles. Copies of one design stay together. 556 pieces were used to choose settings and 606 for the results, which were run once.
* 300 shoppers with two styles, met three to one, and 150 with one. Each likes its own styles and dislikes the rest, and one answer in ten is wrong. Answers are recorded once and given to every model.
* Both sides were tuned on the first half. The averaged vector kept its starting setting. The Gaussian process moved to a shorter length scale (0.45) and less linear weight (0.1).

## Limits

* Simulated shoppers are not people, and seller labels are a rough stand-in for taste. "Modern" and "transitional" overlap.
* The shoppers share the same 606 pieces, so the intervals are narrower than they should be.
* 81% of the labelled pieces come from three Amazon house brands: Rivet, Stone & Beam and Ravenna Home.
